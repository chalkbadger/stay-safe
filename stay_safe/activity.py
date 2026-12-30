import posixpath
import json
import os
from pathlib import Path
import re
import stat
import sys

from .claude import close_folder, folder_entry_metadata, open_folder
from .codex import open_input

SESSION = re.compile(r'[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}')
ID = re.compile(r'[A-Za-z0-9_-]{1,128}')
UNKNOWN = 'starter not recorded'
LIMIT = 4 * 1024 * 1024
USAGE = 'Usage: stay-safe activity PROJECT YYYY-MM-DD YYYY-MM-DD (inclusive UTC dates)'


def unique_fields(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError
    return obj


def invalid(value):
    raise ValueError


def decode(raw):
    obj = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_fields, parse_constant=invalid)
    if not isinstance(obj, dict):
        raise ValueError
    return obj


def calendar_day(value):
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        raise ValueError
    year, month, day = map(int, value.split('-'))
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    days = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    if not year or not 1 <= month <= 12 or not 1 <= day <= days[month - 1]:
        raise ValueError
    return value


def parent_id(item, session):
    links = item.get('sessions')
    if (set(item) != {'type', 'v', 'sessionId', 'sessions'} or type(item['v']) is not int
            or item['v'] != 1 or item['sessionId'] != session or not isinstance(links, list)
            or len(links) != 1 or not isinstance(links[0], dict)):
        raise ValueError
    link = links[0]
    parent = link.get('id')
    if (set(link) != {'type', 'id', 'via', 'started'} or link['type'] != 'claude_code_session'
            or link['via'] != 'subprocess' or link['started'] != session
            or not isinstance(parent, str) or not SESSION.fullmatch(parent) or parent.lower() == session.lower()):
        raise ValueError
    return parent


def prompt_starter(item):
    if (item['type'] != 'user' or item.get('version') not in ('2.1.357', '2.1.358')
            or 'parentUuid' not in item or item['parentUuid'] is not None):
        return UNKNOWN
    fields = item.get('promptSource'), item.get('turnOrigin'), item.get('entrypoint')
    if fields == ('sdk', 'sdk', 'sdk-cli'):
        return 'a program (claude -p or the SDK)'
    if fields == ('typed', 'human', 'cli') and item['version'] == '2.1.358':
        return 'you'
    return UNKNOWN


AUXILIARY = ('queue-operation', 'file-history-snapshot', 'last-prompt', 'summary', 'custom-title',
             'ai-title', 'api-request', 'api-request-blob', 'api-request-route', 'api-request-shape',
             'atis-latch', 'attachment', 'call-started', 'cost-state', 'mode', 'permission-mode',
             'system', 'tools-used')


def reader(parent, name):
    before = folder_entry_metadata(name, parent)
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError
    fd = open_input(name, dir_fd=parent)
    try:
        after = os.fstat(fd)
        if not posixpath.samestat(before, after) or after.st_nlink != 1:
            raise ValueError
        return os.fdopen(fd, 'rb')
    except BaseException:
        os.close(fd)
        raise


class History:
    def __init__(self, project, start, end):
        self.project = project
        self.start = start
        self.end = end
        self.rows = []
        self.gap = False
        self.seen = False
        self.parents = {}

    def transcript(self, folder, name, session, agent=None, workflow=False):
        first = None
        found = damaged = False
        starter = UNKNOWN
        parent = None
        try:
            with reader(folder, name) as stream:
                while raw := stream.readline(LIMIT + 1):
                    if len(raw) > LIMIT:
                        self.gap = damaged = True
                        break
                    try:
                        item = decode(raw)
                        kind = item.get('type')
                        if kind == 'derived-from':
                            if agent or parent or found:
                                raise ValueError
                            parent = parent_id(item, session)
                            continue
                        if kind in AUXILIARY:
                            continue
                        if (kind not in ('user', 'assistant') or item.get('sessionId') != session
                                or item.get('cwd') != self.project
                                or item.get('isSidechain') is not (agent is not None)
                                or item.get('agentId') != agent
                                or not isinstance(item.get('message'), dict)):
                            raise ValueError
                        stamp = item.get('timestamp')
                        if not isinstance(stamp, str) or not re.fullmatch(
                                r'[0-9-]{10}T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:\.[0-9]{3})?Z', stamp):
                            raise ValueError
                        day = calendar_day(stamp[:10])
                        if not found:
                            starter = prompt_starter(item)
                    except (ValueError, RecursionError):
                        self.gap = damaged = True
                        continue
                    found = self.seen = True
                    if self.start <= day <= self.end and (first is None or day < first):
                        first = day
        except (OSError, ValueError):
            self.gap = damaged = True
        if not found:
            self.gap = damaged = True
        if first:
            if agent:
                starter = self.starter(folder, agent, workflow)
            elif damaged:
                starter = UNKNOWN
            elif parent:
                self.parents[session] = parent
            self.rows.append((session, agent or '', first, starter))

    def starter(self, folder, agent, workflow):
        try:
            with reader(folder, f'agent-{agent}.meta.json') as stream:
                raw = stream.read(LIMIT + 1)
                if len(raw) > LIMIT:
                    raise ValueError
                meta = decode(raw)
            for key in ('parentAgentId', 'toolUseId'):
                if key in meta and (not isinstance(meta[key], str) or not ID.fullmatch(meta[key])):
                    raise ValueError
            if meta.get('parentAgentId') == agent:
                raise ValueError
            if meta.get('parentAgentId') or meta.get('toolUseId'):
                return 'another agent'
        except FileNotFoundError:
            pass
        except (OSError, ValueError, RecursionError):
            self.gap = True
            return UNKNOWN
        return 'a script' if workflow else UNKNOWN

    def inspect_folder(self, folder, level='project', session=None):
        names = set(os.listdir(folder))
        if not names or (level == 'session' and 'subagents' not in names):
            self.gap = True
        for name in sorted(names):
            try:
                if level == 'project':
                    if name.endswith('.jsonl') and SESSION.fullmatch(name[:-6]):
                        self.transcript(folder, name, name[:-6])
                        continue
                    if name == 'memory':
                        continue
                    if not SESSION.fullmatch(name):
                        raise ValueError
                    if name + '.jsonl' not in names:
                        self.gap = True
                    child, owner = 'session', name
                elif level == 'session' and name == 'subagents':
                    child, owner = 'helpers', session
                elif level == 'helpers' and name == 'workflows':
                    child, owner = 'runs', session
                elif level == 'runs' and ID.fullmatch(name):
                    child, owner = 'workflow', session
                elif level in ('helpers', 'workflow') and name.startswith('agent-'):
                    if name.endswith('.meta.json') and name[:-10] + '.jsonl' in names:
                        continue
                    if not name.endswith('.jsonl') or not ID.fullmatch(name[6:-6]):
                        raise ValueError
                    self.transcript(folder, name, session, name[6:-6], level == 'workflow')
                    continue
                else:
                    raise ValueError
                sub = open_folder(name, folder)
                try:
                    self.inspect_folder(sub, child, owner)
                finally:
                    close_folder(sub)
            except (OSError, ValueError):
                self.gap = True

    def report(self):
        print('Claude Code activity (first matching UTC day)')
        sessions = {session: i for i, session in enumerate(sorted({row[0] for row in self.rows}), 1)}
        selected = {session for session, agent, _, _ in self.rows if not agent}
        checked = set()
        for child in list(self.parents):
            chain = {}
            while child in self.parents and child not in checked:
                if child in chain:
                    self.gap = True
                    for key in list(chain)[chain[child]:]:
                        self.parents[key] = None
                    break
                chain[child] = len(chain)
                child = self.parents[child]
            checked.update(chain)
        helpers = {}
        for session, agent, day, starter in sorted(self.rows):
            number = sessions[session]
            label = f'Session {number}'
            if agent:
                helpers[number] = helpers.get(number, 0) + 1
                label += f' / helper {helpers[number]}'
            elif session in self.parents:
                parent = self.parents[session]
                if parent is None:
                    starter = UNKNOWN
                elif parent in selected:
                    starter = f'started from Session {sessions[parent]}'
                else:
                    starter = 'parent is outside the selection'
            print(f'{day}  {label}  {starter}')
        if not self.rows:
            print('No matching activity found in supported records.')
        if self.gap or not self.seen:
            print('Not checked: some local records are missing, unreadable or unsupported.')
        print('No record does not mean nothing ran. An agent running as you can change these records.')
        return 2 if self.gap or not self.seen else 0


def activity(args):
    try:
        path, start, end = args
        if not path or path.startswith('-') or start > end:
            raise ValueError
        history = History(path, calendar_day(start), calendar_day(end))
    except ValueError:
        print(USAGE, file=sys.stderr)
        return 1
    try:
        history.project = posixpath.abspath(path)
        home = os.environ.get('HOME')
        if not home or os.name != 'posix' or not posixpath.isabs(home):
            raise ValueError
        root = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path(home) / '.claude')
        key = re.sub('[^a-zA-Z0-9]', '-', history.project)
        if not root.is_absolute() or '..' in root.parts or len(key) > 200:
            raise ValueError
        fd = open_folder(root.anchor)
        try:
            for part in (*root.parts[1:], 'projects', key):
                child = open_folder(part, fd)
                close_folder(fd)
                fd = child
            history.inspect_folder(fd)
        finally:
            close_folder(fd)
    except (ValueError, OSError, AttributeError):
        history.gap = True
    return history.report()
