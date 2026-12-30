"""Opt-in, local Claude Code history. See docs/usage.md for format sources."""
from contextlib import contextmanager, ExitStack
from datetime import date, datetime
import json
import os
from pathlib import Path
import re
import stat
import sys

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


@contextmanager
def directory(parent, name):
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


def reader(parent, name):
    before = os.stat(name, dir_fd=parent, follow_symlinks=False)
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    try:
        after = os.fstat(fd)
        if not os.path.samestat(before, after) or after.st_nlink != 1:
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

    def transcript(self, folder, name, session, agent=None, workflow=False):
        first = None
        found = False
        try:
            with reader(folder, name) as stream:
                while raw := stream.readline(LIMIT + 1):
                    if len(raw) > LIMIT:
                        self.gap = True
                        break
                    try:
                        item = decode(raw)
                        kind = item.get('type')
                        if kind in ('queue-operation', 'file-history-snapshot', 'last-prompt',
                                    'summary', 'custom-title', 'ai-title'):
                            continue
                        if (kind not in ('user', 'assistant') or item.get('sessionId') != session
                                or item.get('cwd') != self.project
                                or item.get('isSidechain') is not (agent is not None)
                                or item.get('agentId') != agent
                                or not isinstance(item.get('message'), dict)):
                            raise ValueError
                        stamp = item.get('timestamp')
                        if not isinstance(stamp, str) or not re.fullmatch(
                                r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{3})?Z', stamp):
                            raise ValueError
                        day = datetime.fromisoformat(stamp[:-1]).date()
                    except (ValueError, RecursionError):
                        self.gap = True
                        continue
                    found = self.seen = True
                    if self.start <= day <= self.end and (first is None or day < first):
                        first = day
        except (OSError, ValueError):
            self.gap = True
        if not found:
            self.gap = True
        if first:
            starter = self.starter(folder, agent, workflow) if agent else UNKNOWN
            self.rows.append((session, agent or '', first, starter))

    def starter(self, folder, agent, workflow):
        # SDK get_subagent_messages reads the spawning Agent call from this sidecar.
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

    def walk(self, folder, level='project', session=None):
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
                with directory(folder, name) as sub:
                    self.walk(sub, child, owner)
            except (OSError, ValueError):
                self.gap = True

    def report(self):
        print('Claude Code activity (first matching UTC day)')
        sessions = {}
        helpers = {}
        for session, agent, day, starter in sorted(self.rows):
            number = sessions.setdefault(session, len(sessions) + 1)
            label = f'Session {number}'
            if agent:
                helpers[number] = helpers.get(number, 0) + 1
                label += f' / helper {helpers[number]}'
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
        if not path or path.startswith('-') or not all(
                re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', arg) for arg in (start, end)) or start > end:
            raise ValueError
        history = History(path, date.fromisoformat(start), date.fromisoformat(end))
    except ValueError:
        print(USAGE, file=sys.stderr)
        return 1
    try:
        history.project = os.path.abspath(path)
        home = os.environ.get('HOME')
        if not home or os.name != 'posix' or not os.path.isabs(home):
            raise ValueError
        root = Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path(home) / '.claude')
        key = re.sub('[^a-zA-Z0-9]', '-', history.project)
        if not root.is_absolute() or '..' in root.parts or len(key) > 200:
            raise ValueError
        with ExitStack() as stack:
            fd = None
            for part in (*root.parts, 'projects', key):
                fd = stack.enter_context(directory(fd, part))
            history.walk(fd)
    except (ValueError, OSError, AttributeError):
        history.gap = True
    return history.report()
