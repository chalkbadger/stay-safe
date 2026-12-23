import contextlib
from collections import Counter
from dataclasses import replace
import io
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.open_cases.cases import LEGACY_READS
from scripts.open_cases.check import CASES, FORMATS, main, scan, verdict
from scripts.open_cases.inputs import INPUTS
from tests.check_open_cases.fixtures import BOOLEAN_CASE, BOOLEAN_INPUTS


CASES_WITH_BOOLEAN = {182: CASES[182], BOOLEAN_CASE.issue: BOOLEAN_CASE, 252: CASES[252]}
LEGACY_FINDINGS = [(*finding, "Configured legacy read warning.") for finding in LEGACY_READS]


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
    return verdict(CASES_WITH_BOOLEAN[issue], side, fmt, result)


class VerdictTests(unittest.TestCase):
    def setUp(self):
        inputs = patch.dict(INPUTS, BOOLEAN_INPUTS)
        inputs.start()
        self.addCleanup(inputs.stop)

    def test_an_early_failure_on_the_second_scan_survives_all_later_passes(self):
        calls, good = Counter(), {}

        def second_scan_fails(pair, side, fmt):
            key = (pair.issue, side, fmt)
            calls[key] += 1
            if pair is BOOLEAN_CASE and side == 'probe':
                return response(fmt, 0, LEGACY_FINDINGS)
            if key not in good:
                good[key] = scan(pair, side, fmt)
            if key == (182, 'probe', 'markdown') and calls[key] == 2:
                return subprocess.CompletedProcess([], -9, b'', b'')
            return good[key]

        output = io.StringIO()
        with patch('scripts.open_cases.check.ISSUES', tuple(CASES_WITH_BOOLEAN)), contextlib.redirect_stdout(output):
            status = main(CASES_WITH_BOOLEAN, scanner=second_scan_fails)
        lines = output.getvalue().splitlines()
        expected = {(issue, side, fmt): 2 for issue in CASES_WITH_BOOLEAN for side in ('probe', 'control') for fmt in FORMATS}
        self.assertEqual(calls, expected)
        self.assertEqual(status, 1)
        self.assertIn('#182 probe markdown run 1: known wrong answer', lines)
        self.assertEqual([s.rstrip() for s in lines if not s.endswith(('known wrong answer', 'expected answer'))],
                         ['#182 probe markdown run 2: scanner crash (exit -9):'])
        self.assertIn('#999 probe markdown run 1: known wrong answer', lines)
        self.assertEqual(lines[-1], '#252 control sarif run 2: expected answer')

    def test_pairs_outside_the_required_inventory_are_named_and_fail_the_check(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = main(CASES_WITH_BOOLEAN)
        self.assertNotEqual(status, 0)
        self.assertIn('#999: unscheduled issue', output.getvalue().splitlines())

    def test_invalid_calendar_reviewer_can_keep_both_calendar_findings(self):
        findings = [(rule, 'config-1:apps.calendar', 'Configured Calendar setting.')
                    for rule in ('destructive_tools', 'self_described_tools')]
        gap = 'Codex cannot load this config because apps.calendar.approvals_reviewer is invalid.'
        for fmt in FORMATS:
            with self.subTest(fmt=fmt):
                passed, msg = outcome(182, 'probe', fmt, response(fmt, 2, LEGACY_FINDINGS + findings, [gap]))
                self.assertFalse(passed)
                self.assertIn('no longer reproduces: exit 2', msg)
                other_app = [(rule, 'config-1:apps.other', text) for rule, _, text in findings]
                passed, msg = outcome(182, 'probe', fmt, response(fmt, 2, LEGACY_FINDINGS + other_app, [gap]))
                self.assertFalse(passed)
                self.assertIn('different wrong answer', msg)

    def test_fix_is_named_only_for_the_issue_specific_result(self):
        correct_gaps = {
            182: 'Codex cannot load this config because apps.calendar.approvals_reviewer is invalid.',
            BOOLEAN_CASE.issue: 'Codex cannot load this config because aws conflicts with supports_websockets.',
        }
        for fmt in FORMATS:
            for issue, gap in correct_gaps.items():
                with self.subTest(issue=issue, fmt=fmt):
                    passed, msg = outcome(issue, 'probe', fmt, response(fmt, 2, LEGACY_FINDINGS, [gap]))
                    self.assertFalse(passed)
                    self.assertIn('no longer reproduces: exit 2', msg)
                    for changed in [gap.replace('cannot load', 'loaded'), 'unrelated configuration gap']:
                        passed, msg = outcome(issue, 'probe', fmt, response(fmt, 2, LEGACY_FINDINGS, [changed]))
                        self.assertFalse(passed)
                        self.assertIn('different wrong answer', msg)

    def test_a_changed_saved_approval_explanation_points_to_252_without_judging_the_wording(self):
        for fmt in FORMATS:
            original = scan(CASES[252], 'probe', fmt)
            with self.subTest(fmt=fmt):
                self.assertEqual(outcome(252, 'probe', fmt, original), (True, 'known wrong answer'))
            if fmt == 'markdown':
                relinked, count = re.subn(rb'/blob/[0-9a-f]{40}/incidents.md#', b'/blob/' + b'f' * 40 + b'/incidents.md#',
                                          original.stdout)
                self.assertGreaterEqual(count, 2)
                relinked_run = subprocess.CompletedProcess([], original.returncode, relinked, original.stderr)
                self.assertEqual(outcome(252, 'probe', fmt, relinked_run), (True, 'known wrong answer'))
                anchors = [b'It covers every command that starts with its saved words.', b'Keep this shortcut']
            else:
                anchors = [b'A saved rule declares matching commands allowed outside the sandbox without prompting.']
            for anchor in anchors:
                for wording in (b'It covers a program named curl elsewhere on disk, unless the file limits paths.',
                                b'Path limits have no effect.', b'Different advice.'):
                    with self.subTest(fmt=fmt, anchor=anchor, wording=wording):
                        opening, heading, finding = original.stdout.partition(b'### Finding 1\n\n')
                        self.assertIn(anchor, finding if fmt == 'markdown' else original.stdout)
                        changed = (opening + heading + finding.replace(anchor, wording, 1) if fmt == 'markdown'
                                   else original.stdout.replace(anchor, wording, 1))
                        run = subprocess.CompletedProcess([], original.returncode, changed, original.stderr)
                        passed, msg = outcome(252, 'probe', fmt, run)
                        self.assertFalse(passed)
                        self.assertIn('saved-approval explanation changed', msg)
                        self.assertIn('https://github.com/chalkbadger/stay-safe/issues/252', msg)
                        self.assertNotIn('no longer reproduces', msg)
                        self.assertNotIn('different wrong answer', msg)

    def test_identifiable_approval_wording_changes_are_reported_alongside_other_changes(self):
        key = ('saved_approval', 'rules-1:prefix_rule.1')
        extra = ('self_described_tools', 'config-1:apps.calendar', 'A separate configured finding.')
        changed = (*key, 'The program may also be found elsewhere on disk.')
        for fmt in FORMATS:
            raw = scan(CASES[252], 'probe', fmt).stdout.decode()
            if fmt == 'markdown':
                old = raw.split('### Finding 1\n\n', 1)[1].split('\n\n*Rule ', 1)[0]
            elif fmt == 'json':
                old = json.loads(raw)['risks'][0]['explanation']
            else:
                old = json.loads(raw)['runs'][0]['results'][0]['message']['text']
            kept = (*key, old)
            for findings, gaps, status, expected in (
                    ([extra, changed], [], 0, 'saved-approval explanation changed'),
                    ([changed], ['Separate inspection gap.'], 2, 'saved-approval explanation changed'),
                    ([changed], [], 2, 'saved-approval explanation changed'),
                    ([extra, kept], [], 0, 'probe result changed'),
                    ([kept], ['Separate inspection gap.'], 2, 'probe result changed'),
                    ([changed, kept], [], 0, 'probe result changed'),
                    ([extra], [], 0, 'probe result changed')):
                with self.subTest(fmt=fmt, findings=len(findings), gaps=gaps, status=status, expected=expected):
                    run = response(fmt, status, findings, gaps)
                    if fmt == 'markdown':
                        run.stdout = run.stdout.replace(b'\n\n*How it has gone wrong:* example', b'')
                    passed, msg = outcome(252, 'probe', fmt, run)
                    self.assertFalse(passed)
                    self.assertTrue(msg.startswith(expected), msg)
                    self.assertIn('https://github.com/chalkbadger/stay-safe/issues/252', msg)

    def test_load_error_with_the_supplied_invalid_value_is_still_wrong(self):
        for fmt in FORMATS:
            for issue, field, value in ((182, 'apps.calendar.approvals_reviewer', '7'),
                                        (BOOLEAN_CASE.issue, 'aws conflicts with supports_websockets', 'true')):
                for leak, expected in ((False, 'no longer reproduces'), (True, 'different wrong answer')):
                    with self.subTest(fmt=fmt, issue=issue, leak=leak):
                        setting = field + (' = ' + value if leak else '')
                        gap = f'Codex cannot load this configuration because {setting} is invalid.'
                        passed, msg = outcome(issue, 'probe', fmt, response(fmt, 2, LEGACY_FINDINGS, [gap]))
                        self.assertFalse(passed)
                        self.assertIn(expected, msg)

    def test_controls_reject_spurious_and_missing_findings_even_at_exit_zero(self):
        for fmt in FORMATS:
            with self.subTest(fmt=fmt):
                result = response(fmt, 0, [('network_access', 'config-1:sandbox_workspace_write', 'unexpected')])
                passed, msg = outcome(BOOLEAN_CASE.issue, 'control', fmt, result)
                self.assertFalse(passed)
                self.assertIn('control changed: exit 0', msg)
                self.assertIn('network_access', msg)
                findings = LEGACY_FINDINGS + [('destructive_tools', 'config-1:apps.calendar', 'Configured Calendar setting.')]
                passed, msg = outcome(182, 'control', fmt, response(fmt, 0, findings))
                self.assertFalse(passed)
                self.assertIn('control changed: exit 0', msg)

    def test_copying_a_clean_control_over_its_probe_fails_the_run(self):
        cases = dict(CASES_WITH_BOOLEAN)
        cases[BOOLEAN_CASE.issue] = replace(BOOLEAN_CASE, probe=BOOLEAN_CASE.control)
        output = io.StringIO()
        with patch('scripts.open_cases.check.ISSUES', tuple(cases)), contextlib.redirect_stdout(output):
            rc = main(cases, lambda pair, side, fmt: response(fmt, 0))
        self.assertNotEqual(rc, 0)
        for fmt in FORMATS:
            self.assertIn(f'#999 probe {fmt} run 1: invalid pair: identical inputs', output.getvalue())
            self.assertNotIn(f'#999 probe {fmt} run 1: known wrong answer', output.getvalue())

    def test_missing_pair_crash_and_unreadable_report_have_separate_failing_results(self):
        cases = dict(CASES_WITH_BOOLEAN)

        def broken(pair, side, fmt):
            if pair is BOOLEAN_CASE:
                return subprocess.CompletedProcess([], -9, b'', b'')
            return subprocess.CompletedProcess([], 0, b'{}', b'')

        output = io.StringIO()
        with patch('scripts.open_cases.check.ISSUES', (*cases, 1000)), contextlib.redirect_stdout(output):
            status = main(cases, broken)
        self.assertNotEqual(status, 0)
        for text in ('#1000 control markdown run 2: skipped case', '#999 probe sarif run 1: scanner crash',
                     '#252 probe json run 2: unreadable report', '#182 control markdown run 1: unreadable report'):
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
                runs = [scan(BOOLEAN_CASE, 'control', 'json', root) for _ in range(2)]
            for run in runs:
                self.assertEqual(run.returncode, 0, run.stderr)
            first, second = (json.loads(run.stdout) for run in runs)
            self.assertFalse({'CODEX_HOME', 'OPENAI_API_KEY', 'PYTHONPATH'}.intersection(first[0]))
            self.assertNotEqual(first[1], second[1])
            self.assertNotEqual(first[2], second[2])
            self.assertNotEqual(first[1], first[2])
            self.assertEqual(first[3:], [['case.toml'], []])
            for code, event in [('import os, sys\ndef guard(event, args):\n'
                                 '    if event == \'os.system\': raise RuntimeError(\'test guard stopped launch\')\n'
                                 'sys.addaudithook(guard)\nos.system(\'exit 0\')', 'os.system'),
                                ('import socket\nsocket.socket()', 'socket.'), ('import subprocess, sys\n'
                                 'subprocess.run([sys.executable, "-c", "pass"])', 'subprocess.')]:
                program.write_text(code)
                run = scan(BOOLEAN_CASE, 'control', 'json', root)
                self.assertEqual(run.returncode, 125)
                self.assertIn('Forbidden scanner operation: ' + event, run.stderr.decode())
