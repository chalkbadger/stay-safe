import json
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from scripts.report_data import report_bundle

from .cases import CASES
from .inputs import INPUTS, InvalidInput, check_input


ROOT = Path(__file__).resolve().parents[2]
ISSUES = (252,)
FORMATS = ('markdown', 'json', 'sarif')
LAUNCH = """
import os, runpy, sys
def forbid(event, args):
    if event.startswith(('socket.', 'subprocess.', 'os.exec', 'os.spawn', 'os.posix_spawn', 'os.fork', 'os.system')):
        os.write(2, ('Forbidden scanner operation: ' + event + '\\n').encode())
        os._exit(125)
sys.addaudithook(forbid)
sys.path.insert(0, sys.argv.pop(1))
bundle = sys.argv.pop(1)
if bundle:
    from stay_safe import chalkbadger_data
    chalkbadger_data.FILENAME = bundle
runpy.run_module('stay_safe', run_name='__main__', alter_sys=True)
"""
OLD_JSON = 'A saved rule declares matching commands allowed outside the sandbox without prompting.'
RECORDED_MARKDOWN = Path(__file__).with_name('252-explanation.txt')
INCIDENT_REVISION = re.compile(r'(https://github\.com/chalkbadger/stay-safe/blob/)[0-9a-f]{40}(/incidents\.md#)')


@dataclass
class Report:
    status: int
    findings: list
    gaps: list
    explanations: list


def require(condition, message):
    if not condition:
        raise ValueError(message)


def records(value):
    require(isinstance(value, list), 'expected a list of report entries')
    return value


def string(value):
    require(isinstance(value, str) and value.strip(), 'expected nonempty report text')
    return value


def structured(fmt, raw):
    data = json.loads(raw)
    if fmt == 'json':
        require(data['harness'] == 'Codex', 'expected a Codex JSON report')
        risks = records(data['risks'])
        return ([(string(r['rule']), string(r['entry'])) for r in risks],
                [string(g) for g in records(data['inspection_gaps'])],
                [" ".join(filter(None, (r.get('title'), string(r['explanation'])))) for r in risks])
    run, = records(data['runs'])
    require(data['version'] == '2.1.0' and run['automationDetails']['id'] == 'Codex'
            and run['tool']['driver']['name'] == 'stay-safe', 'expected one Codex SARIF run')
    invocation, = records(run['invocations'])
    gaps = [string(n['message']['text']) for n in records(invocation['toolExecutionNotifications'])]
    require(invocation['executionSuccessful'] is (not gaps), 'inconsistent SARIF invocation')
    findings, messages = [], []
    for risk in records(run['results']):
        location, = records(risk['locations'])
        logical, = records(location['logicalLocations'])
        findings.append((string(risk['ruleId']), string(logical['fullyQualifiedName'])))
        messages.append(string(risk['message']['text']))
    return findings, gaps, messages


def markdown(raw):
    summary = re.match(r'^# Codex configuration diagnostic\n\n(?:(\d+) config problems?, )?'
                       r'(\d+) findings?, (\d+) things? not checked\.\n', raw)
    require(summary and '\nMade by stay-safe ' in raw, 'missing Markdown report header, summary or footer')
    problems, findings, unchecked = [int(n or 0) for n in summary.groups()]
    before, sep, rest = raw.partition(f'\n## Findings ({findings})\n')
    section, sep2, rest = rest.partition(f'\n## Not checked ({unchecked})\n')
    gap_section, sep3, _ = rest.partition('\n## Your setup\n')
    require(sep and sep2 and sep3, 'missing or inconsistent Markdown sections')
    blocks = re.split(r'^### Finding \d+\n\n', section, flags=re.M)[1:]
    ids, messages = [], []
    for block in blocks:
        match = re.search(r'^\*Rule \[?`([\w]+)`(?:\]\([^\n]*?\))? · (?:setting|rules entry) `([^`]+)`',
                          block, re.M)
        require(match, 'finding has no rule or source entry')
        ids.append(match.groups())
        messages.append(string(block[:match.start()].strip()))
    require(len(ids) == findings, 'Markdown findings disagree with summary')
    gaps = []
    if not problems:
        require('\n## Problems in your config file' not in before, 'undeclared Markdown config problem')
    if not unchecked:
        require('*What to do:*' not in gap_section, 'undeclared Markdown inspection gap')
    if problems:
        heading = f'\n## Problems in your config file ({problems})\n'
        require(heading in before, 'missing Markdown config problem')
        gaps.append(before.split(heading, 1)[1].split('\n## ', 1)[0].strip())
    if unchecked:
        gap_blocks = re.split(r'\n\n---\n\n', gap_section.strip())
        require(len(gap_blocks) == unchecked and all('*What to do:*' in s for s in gap_blocks),
                'Markdown inspection gaps disagree with summary')
        gaps.extend(gap_blocks)
    require(len(gaps) == problems + unchecked, 'unsupported Markdown problem grouping')
    return ids, gaps, messages


def matches(answer, report, fmt):
    if report.status != answer.status or sorted(report.findings) not in (sorted(answer.findings),
                                                                        sorted(answer.findings + answer.optional)):
        return False
    if len(report.gaps) != int(bool(answer.gap)):
        return False
    if answer.gap:
        gap = report.gaps[0].lower().replace('’', "'")
        if answer.withheld and re.search(answer.withheld, gap):
            return False
        if not re.search(r"(?:cannot|can't|could not|couldn't|fails? to|failed to) load", gap):
            return False
        return all(re.search(r'\b' + field + r'\b', gap) for field in answer.gap[1:])
    return True


def scan(pair, side, fmt, root=ROOT):
    with tempfile.TemporaryDirectory() as temp:
        home, project = (Path(temp) / name for name in ('home', 'project'))
        home.mkdir()
        project.mkdir()
        fixture = project / pair.filename
        fixture.write_text(pair.shared + getattr(pair, side), encoding='utf-8')
        args = ['--agent', 'codex', pair.option, pair.filename, '--format', fmt]
        check_input(pair.issue, side, fmt, args, fixture.read_text(encoding='utf-8'))
        env = {'HOME': str(home), 'PATH': '', 'LC_ALL': 'C'}
        bundle = report_bundle(temp) if root == ROOT else ""
        return subprocess.run([sys.executable, '-I', '-B', '-S', '-X', 'utf8', '-c', LAUNCH, str(root), bundle, *args],
                              cwd=project, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=15)


def verdict(pair, side, fmt, run):
    if run is None:
        return False, 'skipped case'
    if run.returncode not in (0, 2) or b'Traceback (most recent call last)' in run.stderr:
        return False, f'scanner crash (exit {run.returncode}): {run.stderr.decode("utf-8", "replace").strip()}'
    try:
        raw = run.stdout.decode('utf-8')
        fields = markdown(raw) if fmt == 'markdown' else structured(fmt, raw)
        report = Report(run.returncode, *fields)
    except (AttributeError, IndexError, KeyError, TypeError, ValueError) as error:
        return False, f'unreadable report (exit {run.returncode}): {error}'
    expected = getattr(pair, 'expected_' + side)
    observation = f'exit {report.status}, findings {report.findings}, gaps {report.gaps}, messages {report.explanations}'
    if pair.issue == 252 and side == 'probe':
        issue_url = 'https://github.com/chalkbadger/stay-safe/issues/252'
        target, = pair.known_wrong.findings
        explanations = [text for finding, text in zip(report.findings, report.explanations) if finding == target]
        if len(explanations) == 1:
            message, = explanations
            recorded = RECORDED_MARKDOWN.read_text(encoding='utf-8').strip()
            if fmt == 'markdown':
                message = INCIDENT_REVISION.sub(r'\g<1>{revision}\2', message)
                expected_messages = (recorded,)
            else:
                opening = recorded.partition('\n\n')[0].replace('**', '')
                expected_messages = (opening, OLD_JSON)
            if message not in expected_messages:
                return False, f'saved-approval explanation changed. See {issue_url}. Observed {observation}'
            if matches(pair.known_wrong, report, fmt):
                return True, 'known wrong answer'
        return False, f'probe result changed. See {issue_url}. Observed {observation}'
    if matches(expected, report, fmt):
        return (True, 'expected answer') if side == 'control' else (False, f'no longer reproduces: {observation}')
    if side == 'probe' and matches(pair.known_wrong, report, fmt):
        return True, 'known wrong answer'
    label = 'control changed' if side == 'control' else 'different wrong answer'
    return False, f'{label}: {observation}'


def main(cases=CASES, scanner=scan):
    ok = True
    for issue in sorted((set(cases) | set(INPUTS)) - set(ISSUES)):
        print(f'#{issue}: unscheduled issue')
        ok = False
    for issue in ISSUES:
        for side in ('probe', 'control'):
            for fmt in FORMATS:
                for n in (1, 2):
                    try:
                        if issue not in cases:
                            passed, message = False, 'skipped case: missing pair'
                        elif issue not in INPUTS:
                            passed, message = False, 'skipped case: missing input expectation'
                        elif cases[issue].probe == cases[issue].control:
                            passed, message = False, 'invalid pair: identical inputs'
                        else:
                            pair = cases[issue]
                            passed, message = verdict(pair, side, fmt, scanner(pair, side, fmt))
                    except InvalidInput as error:
                        passed, message = False, str(error)
                    except (OSError, subprocess.TimeoutExpired) as error:
                        passed, message = False, f'scanner could not finish: {error}'
                    print(f'#{issue} {side} {fmt} run {n}: {message}')
                    ok = ok and passed
    return int(not ok)


if __name__ == '__main__':
    sys.exit(main())
