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
    if item['type'] != 'user' or 'parentUuid' not in item or item['parentUuid'] is not None:
        return UNKNOWN
    fields = item.get('promptSource'), item.get('turnOrigin'), item.get('entrypoint')
    if fields == ('sdk', 'sdk', 'sdk-cli'):
        return 'a program (claude -p or the SDK)'
    if fields == ('typed', 'human', 'cli'):
        return 'you'
    if fields == ('sdk', 'human', 'claude-desktop'):
        return 'you, in the desktop app'
    return UNKNOWN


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
        self.sessions = {}
        self.helpers = {}
        self.helper_days = {}
        self.gaps = {}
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
                        increment(self.gaps, 'transcripts stopped at oversized lines')
                        damaged = True
                        break
                    gap = 'invalid record lines'
                    try:
                        item = decode(raw)
                        kind = item.get('type')
                        if not isinstance(kind, str) or not kind.strip():
                            raise ValueError
                        if kind == 'derived-from':
                            gap = 'invalid parent markers'
                            if agent or parent or found:
                                raise ValueError
                            parent = parent_id(item, session)
                            continue
                        if kind not in ('user', 'assistant'):
                            continue
                        if (item.get('sessionId') != session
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
                        increment(self.gaps, gap)
                        damaged = True
                        continue
                    found = self.seen = True
                    if self.start <= day <= self.end and (first is None or day < first):
                        first = day
        except (OSError, ValueError):
            increment(self.gaps, 'unsafe or unreadable transcripts')
            damaged = True
        if not found and not damaged:
            increment(self.gaps, 'transcripts without activity records')
        if first and agent:
            increment(self.helpers.setdefault(session, {}), self.starter(folder, agent, workflow))
            self.helper_days[session] = min(first, self.helper_days.get(session, first))
        elif first:
            if damaged:
                starter = UNKNOWN
            elif parent:
                self.parents[session] = parent
            self.sessions[session] = first, starter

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
            increment(self.gaps, 'invalid helper metadata files')
            return UNKNOWN
        return 'a script' if workflow else UNKNOWN

    def inspect_folder(self, folder, level='project', session=None):
        names = set(os.listdir(folder))
        if not names:
            increment(self.gaps, 'empty folders')
        elif level == 'session' and 'subagents' not in names:
            increment(self.gaps, 'session folders without subagents')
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
                        increment(self.gaps, 'missing main transcripts')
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
            except ValueError:
                increment(self.gaps, 'unsupported directory entries')
            except OSError:
                increment(self.gaps, 'inaccessible folders')

    def check_cycles(self):
        checked = set()
        for child in list(self.parents):
            chain = {}
            while child in self.parents and child not in checked:
                if child in chain:
                    increment(self.gaps, 'parent cycles')
                    for key in list(chain)[chain[child]:]:
                        self.parents[key] = None
                    break
                chain[child] = len(chain)
                child = self.parents[child]
            checked.update(chain)

    def report(self):
        self.check_cycles()
        days = dict(self.helper_days)
        days.update({key: day for key, (day, _) in self.sessions.items()})
        ordered = sorted(days, key=lambda key: (days[key], key))
        mains = [key for key in ordered if key in self.sessions]
        numbers = {key: i for i, key in enumerate(mains, 1)}
        starters = {}
        lines = []
        total = 0
        for key in ordered:
            if key in self.sessions:
                label = f'Session {numbers[key]}'
                starter = self.sessions[key][1]
                if key in self.parents:
                    parent = self.parents[key]
                    if parent is None:
                        starter = UNKNOWN
                    elif parent in numbers:
                        starter = f'started from Session {numbers[parent]}'
                    else:
                        starter = 'parent is outside the selection'
                category = 'from another session' if self.parents.get(key) else starter
                increment(starters, category)
                label += f'  {starter}'
            else:
                label = 'No matching main session'
            groups = self.helpers.get(key, {})
            count = sum(groups.values())
            total += count
            line = f'{days[key]}  {label}  {quantity(count, "helper")}'
            if len(groups) == 1:
                line += helper_origin(next(iter(groups)))
            lines.append(line)
            if len(groups) > 1:
                for origin in ('another agent', 'a script', UNKNOWN):
                    if origin not in groups:
                        continue
                    lines.append(f'  {quantity(groups[origin], "helper")}{helper_origin(origin)}')
        summary = quantity(len(mains), 'session')
        if starters:
            labels = {'you': 'you', 'you, in the desktop app': 'you in the desktop app',
                      'a program (claude -p or the SDK)': 'by program',
                      'from another session': 'from another session', UNKNOWN: UNKNOWN}
            parts = [f'{starters[key]} {label}' for key, label in labels.items() if key in starters]
            summary += ' (' + ', '.join(parts) + ')'
        print(f'Claude Code activity: {summary}, {quantity(total, "helper")}')
        for line in lines:
            print(line)
        if not lines:
            print('No matching activity found in supported records.')
        if not self.seen and not self.gaps:
            increment(self.gaps, 'projects without transcripts')
        if self.gaps:
            print('Not checked: ' + ', '.join(f'{kind} ({n})' for kind, n in sorted(self.gaps.items(), key=gap_order)))
        print('No record does not mean nothing ran. An agent running as you can change these records.')
        return 2 if self.gaps else 0


def gap_order(item):
    kind, _ = item
    return kind != 'missing main transcripts', kind


def increment(counts, key):
    counts[key] = counts.get(key, 0) + 1


def quantity(count, noun):
    return f'{count} {noun}' if count == 1 else f'{count} {noun}s'


def helper_origin(origin):
    return ' with starter not recorded' if origin == UNKNOWN else f' from {origin}'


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
        increment(history.gaps, 'unavailable project stores')
    return history.report()
