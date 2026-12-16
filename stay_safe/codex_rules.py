import json
import os
import re
import stat

from .codex import BEARER, MAX_BYTES, Reader, exclude_account_files, open_input, public_name


RECORD = re.compile(r'prefix_rule\(pattern=(\[.*\]), decision="allow"\)')
CREDENTIAL_ASSIGNMENT = re.compile(r"(?=[A-Z_])(?:[A-Z0-9_]*_)?(?:TOKEN|SECRET)")
UNCHECKED_RULE_LINES = 'Rules contain lines that are not inspected.'
UNBALANCED = ('Rules file {label} has an unbalanced bracket or quote starting on line {position}; '
              'Codex may ignore every rules file.')
UNBALANCED_WITHHELD = ('A rules file whose name was withheld has an unbalanced bracket or quote starting on line '
                       '{position}; Codex may ignore every rules file.')
UNBALANCED_WITHHELD_MANY = ('{count} rules files whose names were withheld have an unbalanced bracket or quote '
                            'starting on line {position}; Codex may ignore every rules file.')
CLOSERS = {')': '(', ']': '[', '}': '{'}
PROGRAMS = ('git', 'gh', 'npm', 'npx', 'pnpm', 'yarn', 'node', 'python', 'python3', 'pip', 'pip3', 'uv', 'cargo',
            'go', 'make', 'docker', 'kubectl', 'curl', 'wget', 'ssh', 'bash', 'sh', 'rm', 'mv', 'cp', 'chmod')
SHELLS = ('bash', 'sh', 'zsh')
VALUE_OPTIONS = {("git", "grep"): ("-e",), ("grep",): ("-e", "--regexp"), ("curl",): ("-A", "--user-agent")}


def takes_next_word(words, index):
    command = tuple(words[:2]) if words[:2] == ["git", "grep"] else (words[0],)
    return words[index] in VALUE_OPTIONS.get(command, ())


def has_saved_credential(words):
    program = words[0]
    data = False
    for index, word in enumerate(words):
        if data:
            data = False
            if word.startswith("-") and "=" not in word:
                continue
        data = program is not None and takes_next_word(words, index)
        if word == "--":
            program = None
        header, colon, body = word.partition(":")
        if colon and header.lower() == "authorization" and BEARER.fullmatch(body.strip()):
            return True
        name, equals, value = word.partition("=")
        if program == "mysql" and word.startswith("-p"):
            value = word[2:]
        elif program == "curl" and word == "-u" and index + 1 < len(words):
            value = words[index + 1].partition(":")[2]
        elif program and program != "mysql" and word == "--password" and index + 1 < len(words):
            value = words[index + 1]
            if value.startswith("-"):
                continue
        elif not equals or (not (program and name == "--password") and not CREDENTIAL_ASSIGNMENT.fullmatch(name)):
            continue
        if value and not any(c in value for c in "$`") and not re.fullmatch(r"%[A-Za-z_][A-Za-z_0-9]*%", value):
            return True
    return False


def stores_whole_shell_command(words):
    return (len(words) == 3 and words[0].rsplit('/', 1)[-1] in SHELLS and words[1] in ('-c', '-lc')
            and words[2].strip() != '')


def declaration(line):
    record = RECORD.fullmatch(line)
    if record is None:
        return None
    try:
        pattern = json.loads(record[1])
    except (ValueError, RecursionError):
        return None
    if not pattern or not all(isinstance(token, str) for token in pattern):
        return None
    return pattern


def unbalanced_line(text):
    stack, index, line = [], 0, 1
    while index < len(text):
        char = text[index]
        if char == '#':
            end = text.find('\n', index)
            index = len(text) if end < 0 else end
            continue
        if char in '"\'':
            start = line
            quote = char * 3 if text.startswith(char * 3, index) else char
            index += len(quote)
            while not text.startswith(quote, index):
                if index >= len(text) or (len(quote) == 1 and text[index] == '\n'):
                    return start
                step = 2 if text[index] == '\\' else 1
                line += text.count('\n', index, index + step)
                index += step
            index += len(quote)
            continue
        if char == '\n':
            line += 1
        elif char in '([{':
            stack.append((char, line))
        elif char in CLOSERS:
            if not stack or stack[-1][0] != CLOSERS[char]:
                return stack[-1][1] if stack else line
            stack.pop()
        index += 1
    return stack[0][1] if stack else None


def unbalanced_gap(name, line):
    if public_name(name):
        return UNBALANCED.format(label=name, position=line)
    return UNBALANCED_WITHHELD.format(position=line)


@exclude_account_files
def read_file(path, source, *, discovered=False):
    reader = Reader(source)
    try:
        fd = open_input(path)
        with os.fdopen(fd, 'rb') as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                reader.gap('Rules input is not a regular file.')
                return [], sorted(reader.gaps)
            content = stream.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            reader.gap('Rules input exceeds the 1 MiB size limit.')
            return [], sorted(reader.gaps)
        text = content.decode('utf-8')
    except FileNotFoundError:
        if discovered:
            reader.add(['rules'], 'rules file', ['absent'])
        else:
            reader.gap('Selected rules input is missing; its path was withheld.')
        return reader.entries, sorted(reader.gaps)
    except (OSError, ValueError):
        reader.gap('Rules input is unreadable, a symlink or invalid UTF-8; raw errors were withheld.')
        return [], sorted(reader.gaps)

    broken = unbalanced_line(text)
    if broken is not None:
        reader.gap(unbalanced_gap(path.name, broken))
    for index, line in enumerate(text.split('\n'), 1):
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        pattern = declaration(line)
        if pattern is None:
            reader.gap(UNCHECKED_RULE_LINES)
            continue
        observations = [f'program: {name}' for name in PROGRAMS if name == pattern[0]] + [f'tokens: {len(pattern)}']
        if len(pattern) == 1:
            observations.append('broad: one-token prefix')
        facts = {'saved_approval': True}
        if has_saved_credential(pattern):
            facts['saved_credential'] = True
        elif stores_whole_shell_command(pattern):
            facts['whole_shell_command'] = True
        reader.add(['prefix_rule', str(index)], 'saved approval', observations, facts)
    return reader.entries, sorted(reader.gaps)


def other_files(path, source):
    directory = path.parents[0]
    try:
        names = os.listdir(directory)
    except FileNotFoundError:
        return []
    except OSError:
        return [f'{source}: The rules directory cannot be listed; '
                'other rules files may exist and were not inspected.']
    gaps, withheld = set(), {}
    for name in names:
        if name in ('.rules', 'default.rules') or not name.endswith('.rules'):
            continue
        try:
            mode = (directory / name).lstat().st_mode
        except OSError:
            gaps.add(f'{source}: A rules entry could not be checked to determine whether it is a file.')
        else:
            if stat.S_ISREG(mode):
                gaps.add(f'{source}: Other rules files exist and were not inspected.')
                broken = sibling_line(directory / name)
                if broken is not None and public_name(name):
                    gaps.add(f'{source}: {unbalanced_gap(name, broken)}')
                elif broken is not None:
                    withheld[broken] = withheld.get(broken, 0) + 1
    for broken, count in withheld.items():
        message = UNBALANCED_WITHHELD_MANY if count > 1 else UNBALANCED_WITHHELD
        gaps.add(f'{source}: {message.format(count=count, position=broken)}')
    return sorted(gaps)


def sibling_line(path):
    try:
        with os.fdopen(open_input(path), 'rb') as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return None
            content = stream.read(MAX_BYTES + 1)
        return None if len(content) > MAX_BYTES else unbalanced_line(content.decode('utf-8'))
    except (OSError, ValueError):
        return None
