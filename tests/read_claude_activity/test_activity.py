import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SESSION = '11111111-2222-4333-8444-555555555555'
OTHER = 'aaaaaaaa-2222-4333-8444-555555555555'
LOGIN = 'private-login@example.invalid'
DATES = ('2026-01-02', '2026-01-03')
DRIVER = """
import os, sys
from stay_safe import cli
def audit(event, args):
    if event == 'open':
        path, _, flags = args
        if flags & (os.O_CREAT | os.O_WRONLY | os.O_RDWR | os.O_TRUNC):
            sys.exit(81)
        if isinstance(path, str) and any(x in path for x in ('forbidden', 'private-login', 'bbbbbbbb')):
            sys.exit(82)
        if len(sys.argv) == 1 and isinstance(path, str) and ('projects/' in path or path.endswith('.jsonl')):
            sys.exit(83)
    if event.startswith('socket.') or event in ('os.remove', 'os.mkdir', 'os.rename', 'os.truncate'):
        sys.exit(84)
sys.addaudithook(audit)
sys.exit(cli.main())
"""


class Activity(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.project = self.home / 'sample.project'
        self.project.mkdir()
        self.store = self.home / '.claude/projects' / re.sub('[^a-zA-Z0-9]', '-', str(self.project))
        self.main = self.store / (SESSION + '.jsonl')
        self.helpers = self.store / SESSION / 'subagents'

    def invoke(self, *args):
        result = subprocess.run([sys.executable, '-B', '-c', DRIVER, *args], cwd=self.project,
                                env={'HOME': str(self.home), 'PYTHONPATH': str(ROOT), 'PATH': os.defpath},
                                capture_output=True, text=True, timeout=15)
        self.assertNotIn(LOGIN, result.stdout + result.stderr)
        self.assertNotIn(str(self.home), result.stdout + result.stderr)
        return result

    def record(self, **fields):
        return dict({'type': 'user', 'sessionId': SESSION, 'cwd': str(self.project),
                     'timestamp': '2026-01-02T00:00:00.000Z', 'isSidechain': False,
                     'message': {'role': 'user', 'content': LOGIN}}, **fields)

    def write(self, path, *items):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(item) + '\n' for item in items))

    def check(self, status=0, project='.'):
        result = self.invoke('activity', project, *DATES)
        self.assertEqual(result.returncode, status, result)
        self.assertEqual(result.stderr, '')
        self.assertIn('Claude Code activity', result.stdout)
        self.assertEqual('Not checked' in result.stdout, status == 2)
        return result.stdout

    # Why: #1760
    def test_starters_and_scope(self):
        self.write(self.main, {'type': 'queue-operation', 'sessionId': SESSION, 'content': LOGIN},
                   self.record(permissionMode='auto', starter='me', command=LOGIN, result=LOGIN),
                   self.record(type='assistant', timestamp='2026-01-03T23:59:59.999Z'))
        self.write(self.store / (OTHER + '.jsonl'),
                   self.record(sessionId=OTHER, timestamp='2026-01-01T23:59:59.999Z'),
                   self.record(sessionId=OTHER, timestamp='2026-01-04T00:00:00.000Z'))
        self.write(self.store.parent / 'forbidden' / (SESSION + '.jsonl'), self.record())
        for agent in ('a11', 'a22'):
            self.write(self.helpers / f'agent-{agent}.jsonl', self.record(agentId=agent, isSidechain=True))
        self.write(self.helpers / 'agent-a11.meta.json', {'toolUseId': 'toolu_demo', 'description': LOGIN})
        self.write(self.helpers / 'workflows/run1/agent-a33.jsonl',
                   self.record(agentId='a33', isSidechain=True, timestamp='2026-01-03T23:59:59.999Z'))
        output = self.check()
        self.assertEqual(output, self.check(project=str(self.project)))
        self.assertEqual(output.splitlines()[:-1], [
            'Claude Code activity: 1 session (1 starter not recorded), 3 helpers',
            '2026-01-02  Session 1  starter not recorded  3 helpers',
            '  1 helper from another agent',
            '  1 helper from a script',
            '  1 helper with starter not recorded'])
        self.assertIn('No record does not mean nothing ran', output)
        self.assertIn('An agent running as you can change these records', output)
        for value in (SESSION, 'toolu_demo', 'a11', 'sample.project'):
            self.assertNotIn(value, output)

    # Why: #1760
    def test_incomplete(self):
        self.assertNotIn('Session 1', self.check(2))
        self.write(self.main, self.record())
        for damaged in ('', LOGIN, '[]', '{"type":"unknown"}', '{"type":"user","type":"user"}',
                        json.dumps(self.record(timestamp='2026-02-31T00:00:00Z')),
                        json.dumps(self.record(sessionId=SESSION)),
                        json.dumps(self.record(sessionId=OTHER, cwd=str(self.home / 'sample-project')))):
            with self.subTest(damaged=damaged):
                (self.store / (OTHER + '.jsonl')).write_text(damaged)
                output = self.check(2)
                self.assertIn('Session 1  starter not recorded', output)
                self.assertNotIn('Session 2', output)

    # Why: #1760
    def test_preserves_helper(self):
        self.write(self.helpers / 'agent-a11.jsonl', self.record(isSidechain=True, agentId='a11'))
        self.write(self.helpers / 'agent-a11.meta.json', {'toolUseId': [LOGIN]})
        output = self.check(2)
        self.assertIn('0 sessions, 1 helper', output)
        self.assertIn('2026-01-02  No matching main session  1 helper with starter not recorded', output)
        self.assertIn('Not checked: missing main transcripts (1), invalid helper metadata files (1)', output)

    # Why: #1760
    def test_only_selected_regular_files(self):
        self.write(self.main, self.record(command=LOGIN))
        before = self.main.read_bytes()
        self.write(self.store / (LOGIN + '.jsonl'), self.record())
        self.write(self.home / 'forbidden', self.record(sessionId=OTHER))
        (self.store / (OTHER + '.jsonl')).symlink_to(self.home / 'forbidden')
        self.helpers.parent.mkdir()
        self.helpers.symlink_to(self.home)
        os.mkfifo(self.store / ('bbbbbbbb' + OTHER[8:] + '.jsonl'))
        output = self.check(2)
        self.assertIn('Session 1  starter not recorded', output)
        self.assertNotIn('Session 2', output)
        self.assertIn('Not checked: inaccessible folders (1), unsafe or unreadable transcripts (2), '
                      'unsupported directory entries (1)', output)
        self.assertEqual(self.main.read_bytes(), before)
        self.store.rename(self.home / 'forbidden-folder')
        self.store.symlink_to(self.home / 'forbidden-folder')
        self.assertNotIn('Session 1', self.check(2))

    # Why: #1760
    def test_arguments(self):
        for args in ((), ('.',), ('.', *reversed(DATES)), ('.', LOGIN, DATES[1]),
                     ('.', '2026-01-01', '2026-02-29'), ('.', *DATES, '--save')):
            result = self.invoke('activity', *args)
            self.assertEqual(result.returncode, 1)
            self.assertIn('activity PROJECT', result.stderr)
            self.assertEqual(result.stdout, '')

    # Why: #1760
    def test_plain_scan(self):
        self.write(self.main, self.record())
        self.write(self.home / '.claude/settings.json', {})
        result = self.invoke()
        self.assertIn(result.returncode, (0, 2), result)
        self.assertIn('Claude Code', result.stdout)
        self.assertNotIn('Claude Code activity', result.stdout)

    # Why: #1760
    def test_valid_history_outside_window(self):
        self.write(self.main, self.record(timestamp='2025-12-31T12:00:00Z'))
        output = self.check()
        self.assertIn('No matching activity', output)
        self.assertNotIn('Session 1', output)

    # Why: #1760
    def test_damaged_lines_keep_neighbor_and_flag_gaps(self):
        self.write(self.main, self.record(), self.record(type='unsupported', content=LOGIN))
        with self.main.open('ab') as stream:
            stream.write(b'\xff\n')
            stream.write(b'{"type":"user","type":"user"}\n')
        self.assertIn('Session 1  starter not recorded', self.check(2))
        self.write(self.main, self.record())
        self.write(self.store / 'old-layout.jsonl', self.record())
        self.assertIn('Session 1  starter not recorded', self.check(2))

    def marker(self, parent=SESSION, **fields):
        return dict({'type': 'derived-from', 'v': 1, 'sessionId': OTHER,
                     'sessions': [{'type': 'claude_code_session', 'id': parent,
                                   'via': 'subprocess', 'started': OTHER}]}, **fields)

    def prompt(self, source, **fields):
        origin, entry = {'typed': ('human', 'cli'), 'sdk': ('sdk', 'sdk-cli')}[source]
        return self.record(**dict(dict(promptSource=source, turnOrigin=origin, entrypoint=entry,
                                       version='2.1.358', parentUuid=None), **fields))

    # Why: #1760
    def test_recorded_parent_after_selection(self):
        self.write(self.main, self.prompt('typed'))
        child = self.store / (OTHER + '.jsonl')
        self.write(child, self.marker(), self.prompt('sdk', sessionId=OTHER))
        output = self.check()
        self.assertIn('Session 1  you', output)
        self.assertIn('Session 2  started from Session 1', output)
        self.assertNotIn(OTHER, output)
        self.assertNotIn(SESSION, output)
        self.write(self.main, self.prompt('typed', timestamp='2026-01-01T23:59:59Z'))
        output = self.check()
        self.assertIn('Session 1  parent is outside the selection', output)
        self.assertNotIn('Session 2', output)

    # Why: #1760
    def test_first_prompt_metadata(self):
        self.write(self.main, {'type': 'mode'}, self.prompt('sdk'), self.prompt('typed'))
        self.assertIn('Session 1  a program (claude -p or the SDK)', self.check())
        self.write(self.main, self.prompt('typed', version='2.1.1'), self.prompt('sdk'))
        self.assertIn('Session 1  you  0 helpers', self.check())
        for first in (self.record(), self.prompt('sdk', turnOrigin='human'),
                      self.prompt('sdk', entrypoint='cli'), self.prompt('typed', parentUuid=OTHER),
                      self.record(content=self.marker(), starter='you'),
                      self.prompt('typed', turnOrigin=LOGIN), self.record(type='assistant')):
            self.write(self.main, first, self.prompt('typed'))
            self.assertIn('Session 1  starter not recorded', self.check())

    # Why: #1760
    def test_rejects_unreliable_parent(self):
        path = self.store / (OTHER + '.jsonl')
        first = self.prompt('sdk', sessionId=OTHER)
        for marker in (self.marker(v=True), self.marker(v=2), self.marker(OTHER),
                       self.marker(LOGIN), self.marker(sessionId=SESSION), self.marker(sessions=[]),
                       self.marker(sessions=[LOGIN]), self.marker(sessions=[{}, {}]),
                       self.marker(sessions=[dict(self.marker()['sessions'][0], started=SESSION)]),
                       self.marker(sessions=[dict(self.marker()['sessions'][0], via='shell')])):
            self.write(path, marker, first)
            self.assertIn('Session 1  starter not recorded', self.check(2))
        for rows in ((self.marker(), self.marker(), first), (first, self.marker())):
            self.write(path, *rows)
            self.assertIn('Session 1  starter not recorded', self.check(2))

    # Why: #1760
    def test_cyclic_links(self):
        reverse = self.marker(OTHER, sessionId=SESSION)
        reverse['sessions'][0]['started'] = SESSION
        self.write(self.main, reverse, self.prompt('typed'))
        self.write(self.store / (OTHER + '.jsonl'), self.marker(), self.prompt('sdk', sessionId=OTHER))
        output = self.check(2)
        self.assertIn('Session 1  starter not recorded', output)
        self.assertIn('Session 2  starter not recorded', output)
        self.assertNotIn('started from', output)
        self.assertIn('Not checked: parent cycles (1)', output)

    # Why: #1760
    def test_other_row_types_preserve_starters(self):
        for extras in ([{'type': 'data-flow-records', 'v': 1, 'sessionId': OTHER, 'records': []},
                        {'type': 'declined-call', 'sessionId': OTHER, 'call': {}}],
                       [{'type': 'invented-future-row', 'content': LOGIN, 'parent': LOGIN}]):
            self.write(self.main, dict(extras[0], sessionId=SESSION), self.prompt('typed'),
                       dict(extras[-1], sessionId=SESSION))
            self.write(self.store / (OTHER + '.jsonl'), self.marker(), *extras,
                       self.prompt('sdk', sessionId=OTHER), *extras)
            output = self.check()
            self.assertIn('Session 1  you', output)
            self.assertIn('Session 2  started from Session 1', output)

    # Why: #1760
    def test_broken_records_clear_starter(self):
        child = self.store / (OTHER + '.jsonl')
        for bad in ({}, {'type': None}, {'type': []}, {'type': ' '}, {'type': 'user'},
                    {'type': 'assistant'}, self.marker(v=2), self.marker(sessions=[])):
            self.write(child, bad, self.prompt('sdk', sessionId=OTHER))
            self.assertIn('Session 1  starter not recorded', self.check(2))
        self.write(child, self.marker(), self.prompt('sdk', sessionId=OTHER))
        with child.open('a') as stream:
            stream.write('{')
        self.assertIn('Session 1  starter not recorded', self.check(2))

    # Why: #1760
    def test_parent_agent_without_tool_id(self):
        self.write(self.main, self.record())
        self.write(self.helpers / 'agent-a11.jsonl', self.record(isSidechain=True, agentId='a11'))
        self.write(self.helpers / 'agent-a11.meta.json', {'parentAgentId': 'a99'})
        self.assertIn('Session 1  starter not recorded  1 helper from another agent', self.check())

    # Why: #1760
    def test_typed_version_boundary(self):
        self.write(self.main, self.prompt('typed', version='2.1.357'))
        self.assertIn('Session 1  you  0 helpers', self.check())

    # Why: #1760
    def test_program_version_boundary(self):
        self.write(self.main, self.prompt('sdk', version='2.1.357'))
        self.assertIn('Session 1  a program (claude -p or the SDK)', self.check())
        self.write(self.main, self.prompt('sdk', version='2.1.1'))
        self.assertIn('Session 1  a program (claude -p or the SDK)', self.check())

    # Why: #1760
    def test_missing_parent_uuid(self):
        for source in ('sdk', 'typed'):
            prompt = self.prompt(source)
            del prompt['parentUuid']
            self.write(self.main, prompt)
            self.assertIn('Session 1  starter not recorded', self.check())

    # Why: #1760
    def test_hard_linked_transcript(self):
        self.write(self.main, self.prompt('typed'))
        self.assertIn('Session 1  you', self.check())
        os.link(self.main, self.project / 'copy.jsonl')
        self.assertNotIn('Session 1', self.check(2))

    # Why: #1760
    def test_older_prompt_labels(self):
        desktop = self.prompt('sdk', turnOrigin='human', entrypoint='claude-desktop')
        for version in ('2.1.311', '2.1.347', None):
            for prompt, expected in ((self.prompt('typed'), 'you'), (desktop, 'you, in the desktop app'),
                                     (self.prompt('sdk'), 'a program (claude -p or the SDK)')):
                with self.subTest(version=version, starter=expected):
                    first = dict(prompt, version=version)
                    if version is None:
                        del first['version']
                    self.write(self.main, first, self.prompt('typed'))
                    self.assertEqual(self.check().splitlines()[1], f'2026-01-02  Session 1  {expected}  0 helpers')
        for field in ('promptSource', 'turnOrigin', 'entrypoint'):
            first = desktop.copy()
            del first[field]
            for row in (first, dict(desktop, **{field: LOGIN})):
                self.write(self.main, row, desktop)
                self.assertIn('Session 1  starter not recorded', self.check())

    # Why: #1760
    def test_order_and_grouping(self):
        self.write(self.main, self.prompt('typed', timestamp='2026-01-03T12:00:00Z'))
        self.write(self.store / (OTHER + '.jsonl'), self.marker(), self.prompt('sdk', sessionId=OTHER))
        for agent in ('a11', 'a22'):
            self.write(self.helpers / f'agent-{agent}.jsonl', self.record(agentId=agent, isSidechain=True))
            self.write(self.helpers / f'agent-{agent}.meta.json', {'toolUseId': 'toolu_demo'})
        self.assertEqual(self.check().splitlines()[:-1], [
            'Claude Code activity: 2 sessions (1 you, 1 from another session), 2 helpers',
            '2026-01-02  Session 1  started from Session 2  0 helpers',
            '2026-01-03  Session 2  you  2 helpers from another agent'])

    # Why: #1760
    def test_gap_counts(self):
        self.write(self.main, self.prompt('typed'), {}, [], self.record(timestamp=LOGIN))
        self.write(self.store / (OTHER + '.jsonl'), self.marker(v=2), self.record(sessionId=OTHER))
        self.write(self.store / (LOGIN + '.jsonl'), self.record())
        output = self.check(2)
        self.assertEqual(output.splitlines()[-2], 'Not checked: invalid parent markers (1), '
                         'invalid record lines (3), unsupported directory entries (1)')
        for value in (SESSION, OTHER, 'sample.project'):
            self.assertNotIn(value, output)
