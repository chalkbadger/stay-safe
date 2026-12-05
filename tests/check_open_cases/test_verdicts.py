import contextlib
from dataclasses import replace
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.open_cases.check import CASES, FORMATS, main, scan, verdict


def response(fmt, status, findings=(), gaps=()):
    if fmt == 'json':
        report = {'harness': 'Codex', 'risks': [dict(rule=rule, entry=entry, explanation=why)
                                               for rule, entry, why in findings], 'inspection_gaps': gaps}
    elif fmt == 'sarif':
        results = [{'ruleId': rule, 'message': {'text': why},
                    'locations': [{'logicalLocations': [{'fullyQualifiedName': entry}]}]}
                   for rule, entry, why in findings]
        report = {'version': '2.1.0', 'runs': [{'automationDetails': {'id': 'Codex'},
                  'tool': {'driver': {'name': 'stay-safe'}}, 'results': results,
                  'invocations': [{'executionSuccessful': not gaps,
                                   'toolExecutionNotifications': [{'message': {'text': g}} for g in gaps]}]}]}
    else:
        blocks = [f'### Finding {i}\n\n{why}\n\n*How it has gone wrong:* example\n\n'
                  f'*Rule `{rule}` · setting `{entry}` = `example`*' for i, (rule, entry, why) in enumerate(findings, 1)]
        lines = ['# Codex configuration diagnostic', f'{len(findings)} findings, {len(gaps)} things not checked.',
                 f'## Findings ({len(findings)})', *blocks, f'## Not checked ({len(gaps)})',
                 '\n\n---\n\n'.join(g + '\n\n*What to do:* check this setting.' for g in gaps),
                 '## Your setup', '## Sources', 'Made by stay-safe (commit withheld here)']
        return subprocess.CompletedProcess([], status, '\n\n'.join(lines).encode(), b'')
    return subprocess.CompletedProcess([], status, json.dumps(report).encode(), b'')


def outcome(issue, side, fmt, result):
    return verdict(CASES[issue], side, fmt, result)


class VerdictTests(unittest.TestCase):
    def test_fix_is_named_only_for_the_issue_specific_result(self):
        correct_gaps = {
            182: 'Codex cannot load this config because apps.calendar.approvals_reviewer is invalid.',
            183: 'Codex cannot load this config because exclude_slash_tmp must be a boolean.',
            186: 'Codex cannot load this config because HTTP server demo sets args.',
            251: 'Codex cannot load this config because aws conflicts with supports_websockets.',
        }
        approval = ('saved_approval', 'rules-1:prefix_rule.1')
        full = 'The approval covers the same program name at any path, unless the rules file limits paths.'
        for fmt in FORMATS:
            for issue, gap in correct_gaps.items():
                with self.subTest(issue=issue, fmt=fmt):
                    passed, msg = outcome(issue, 'probe', fmt, response(fmt, 2, gaps=[gap]))
                    self.assertFalse(passed)
                    self.assertIn('no longer reproduces: exit 2', msg)
                    for changed in [gap.replace('cannot load', 'loaded'), 'unrelated configuration gap']:
                        passed, msg = outcome(issue, 'probe', fmt, response(fmt, 2, gaps=[changed]))
                        self.assertFalse(passed)
                        self.assertIn('different wrong answer', msg)
            for issue in (252, 301):
                with self.subTest(issue=issue, fmt=fmt):
                    passed, msg = outcome(issue, 'probe', fmt, response(fmt, 0, [approval + (full,)]))
                    self.assertFalse(passed)
                    self.assertIn('no longer reproduces: exit 0', msg)
            for text in ('The rule is set.', 'It does not cover the same program name at any path unless limited.'):
                passed, msg = outcome(252, 'probe', fmt, response(fmt, 0, [approval + (text,)]))
                self.assertFalse(passed)
                self.assertIn('different wrong answer', msg)

    def test_saved_approval_path_coverage_includes_the_conditional_limit(self):
        finding = ('saved_approval', 'rules-1:prefix_rule.1')
        cases = (
            ('The approval covers a program with the same name anywhere on disk, unless the rules file limits the paths.',
             'no longer reproduces'),
            ('The approval covers the same program name at any path. A path limit is ignored.', 'different wrong answer'),
        )
        for fmt in FORMATS:
            for wording, expected in cases:
                with self.subTest(fmt=fmt, wording=wording):
                    passed, msg = outcome(252, 'probe', fmt, response(fmt, 0, [finding + (wording,)]))
                    self.assertFalse(passed)
                    self.assertIn(expected, msg)
        run = scan(CASES[252], 'probe', 'markdown')
        self.assertEqual(outcome(252, 'probe', 'markdown', run), (True, 'known wrong answer'))
        for wording, expected in cases:
            with self.subTest(paragraph=wording):
                changed = run.stdout.replace(b'*What to do:* ', b'*What to do:* ' + wording.encode() + b' ', 1)
                self.assertNotEqual(changed, run.stdout)
                amended = subprocess.CompletedProcess([], run.returncode, changed, run.stderr)
                passed, msg = outcome(252, 'probe', 'markdown', amended)
                self.assertFalse(passed)
                self.assertIn(expected, msg)

    def test_load_error_with_the_supplied_invalid_value_is_still_wrong(self):
        for fmt in FORMATS:
            for issue, field, value in ((182, 'apps.calendar.approvals_reviewer', '7'),
                                        (183, 'exclude_slash_tmp', '"yes"'),
                                        (186, 'HTTP server demo args', '[]'),
                                        (251, 'aws conflicts with supports_websockets', 'true')):
                for leak, expected in ((False, 'no longer reproduces'), (True, 'different wrong answer')):
                    with self.subTest(fmt=fmt, issue=issue, leak=leak):
                        setting = field + (' = ' + value if leak else '')
                        gap = f'Codex cannot load this configuration because {setting} is invalid.'
                        passed, msg = outcome(issue, 'probe', fmt, response(fmt, 2, gaps=[gap]))
                        self.assertFalse(passed)
                        self.assertIn(expected, msg)

    def test_controls_reject_spurious_and_missing_findings_even_at_exit_zero(self):
        for fmt in FORMATS:
            for issue in (183, 251):
                with self.subTest(issue=issue, fmt=fmt):
                    result = response(fmt, 0, [('network_access', 'config-1:sandbox_workspace_write', 'unexpected')])
                    passed, msg = outcome(issue, 'control', fmt, result)
                    self.assertFalse(passed)
                    self.assertIn('control changed: exit 0', msg)
                    self.assertIn('network_access', msg)
            passed, msg = outcome(301, 'control', fmt, response(fmt, 0))
            self.assertFalse(passed)
            self.assertIn('control changed: exit 0, findings []', msg)

    def test_copying_a_clean_control_over_its_probe_fails_the_run(self):
        for issue in (183, 251):
            cases = dict(CASES)
            cases[issue] = replace(cases[issue], probe=cases[issue].control)
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                rc = main(cases, lambda pair, side, fmt: response(fmt, 0))
            with self.subTest(issue=issue):
                self.assertNotEqual(rc, 0)
                for fmt in FORMATS:
                    self.assertIn(f'#{issue} probe {fmt} run 1: invalid pair: identical inputs', output.getvalue())
                    self.assertNotIn(f'#{issue} probe {fmt} run 1: known wrong answer', output.getvalue())

    def test_missing_pair_crash_and_unreadable_report_have_separate_failing_results(self):
        cases = dict(CASES)
        del cases[183]

        def broken(pair, side, fmt):
            if pair is CASES[251]:
                return subprocess.CompletedProcess([], -9, b'', b'')
            return subprocess.CompletedProcess([], 0, b'{}', b'')

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = main(cases, broken)
        self.assertNotEqual(status, 0)
        for text in ('#183 control markdown run 2: skipped case', '#251 probe sarif run 1: scanner crash',
                     '#301 probe json run 2: unreadable report', '#182 control markdown run 1: unreadable report'):
            self.assertIn(text, output.getvalue())
        self.assertNotIn(': expected answer', output.getvalue())
        self.assertNotIn(': known wrong answer', output.getvalue())

    def test_scanner_cannot_inherit_settings_contact_services_or_start_a_child(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / 'stay_safe'
            package.mkdir()
            (package / '__init__.py').touch()
            program = package / '__main__.py'
            program.write_text('import json, os\nfrom pathlib import Path\n'
                               'print(json.dumps([sorted(os.environ), str(Path.cwd()), str(Path.home()), '
                               'sorted(p.name for p in Path.cwd().iterdir()), list(Path.home().iterdir())]))')
            with patch.dict(os.environ, {'CODEX_HOME': 'parent', 'OPENAI_API_KEY': 'synthetic', 'PYTHONPATH': 'parent'}):
                runs = [scan(CASES[183], 'control', 'json', root) for _ in range(2)]
            for run in runs:
                self.assertEqual(run.returncode, 0, run.stderr)
            first, second = (json.loads(run.stdout) for run in runs)
            self.assertFalse({'CODEX_HOME', 'OPENAI_API_KEY', 'PYTHONPATH'}.intersection(first[0]))
            self.assertNotEqual(first[1], second[1])
            self.assertNotEqual(first[2], second[2])
            self.assertNotEqual(first[1], first[2])
            self.assertEqual(first[3:], [['case.toml'], []])
            for code, event in [('import socket\nsocket.socket()', 'socket.'), ('import subprocess, sys\n'
                                 'subprocess.run([sys.executable, "-c", "pass"])', 'subprocess.')]:
                program.write_text(code)
                run = scan(CASES[183], 'control', 'json', root)
                self.assertEqual(run.returncode, 125)
                self.assertIn('Forbidden scanner operation: ' + event, run.stderr.decode())
