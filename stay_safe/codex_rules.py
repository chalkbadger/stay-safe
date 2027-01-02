import json
import os
import re
import stat

from . import provenance as inventory
from .claims.secrets import BEARER
from .codex import MAX_BYTES, Reader, bounded_read, exclude_account_files, open_input, public_name


RULE_START = re.compile(r'prefix_rule[ \t]*\(')
RULE_END = re.compile(r'[ \t\r]*(?:#[^\n]*)?(?=\n|\Z)')
LAYOUT = r'(?:[ \t\r\n]|#[^\n]*\n)*'
STRING = r'"(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"'
ARGUMENT = re.compile(rf'{LAYOUT}([a-z_]+){LAYOUT}={LAYOUT}')
DELIMITER = re.compile(rf'{LAYOUT}([,)])')
CLOSE = re.compile(rf'{LAYOUT}\)')
PATTERN_WORD = re.compile(rf'({STRING})|#[^\n]*')
CREDENTIAL_ASSIGNMENT = re.compile(r"(?=[A-Z_])(?:[A-Z0-9_]*_)?(?:TOKEN|SECRET)")
UNCHECKED_RULE_LINES = 'Rules contain lines that are not inspected.'
RESTART_RULES = "Restart Codex after editing the rules file."
RESTRICTIVE_RULE_LINES = UNCHECKED_RULE_LINES + " " + RESTART_RULES
RULE_LIMITS = (UNCHECKED_RULE_LINES, RESTRICTIVE_RULE_LINES)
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


def literal_list(item, *, empty=False):
    items = rf'(?:{item}){LAYOUT}(?:,{LAYOUT}(?:{item}){LAYOUT})*(?:,{LAYOUT})?'
    optional = "?" if empty else ""
    return rf'\[{LAYOUT}(?:{items}){optional}\]'


WORD_LIST = literal_list(STRING)
SIMPLE_EXAMPLE = r'''"(?=[^"\n]*[^\s"'\\])[^"'\\\x00-\x1f]*"'''
EXAMPLE_LIST = re.compile(literal_list(rf'{SIMPLE_EXAMPLE}|{WORD_LIST}', empty=True))
ARGUMENT_VALUES = {
    'pattern': re.compile(WORD_LIST),
    'decision': re.compile(r'"(?:allow|prompt|forbidden)"'),
    'justification': re.compile(STRING),
    'match': EXAMPLE_LIST,
    'not_match': EXAMPLE_LIST,
}


def declaration(text, start):
    opening = RULE_START.match(text, start)
    if opening is None:
        return None
    position = opening.end()
    arguments = {}
    while True:
        closing = CLOSE.match(text, position)
        if closing:
            position = closing.end()
            break
        argument = ARGUMENT.match(text, position)
        if argument is None:
            return None
        name = argument[1]
        if name not in ARGUMENT_VALUES or name in arguments:
            return None
        value = ARGUMENT_VALUES[name].match(text, argument.end())
        if value is None:
            return None
        arguments[name] = value
        delimiter = DELIMITER.match(text, value.end())
        if delimiter is None:
            return None
        position = delimiter.end()
        if delimiter[1] == ')':
            break

    pattern = arguments.get('pattern')
    if pattern is None or RULE_END.match(text, position) is None:
        return None
    justification = arguments.get('justification')
    if justification and not json.loads(justification[0]).strip():
        return None
    if 'decision' in arguments and arguments['decision'][0] != '"allow"':
        return None, position
    words = [json.loads(m[1]) for m in PATTERN_WORD.finditer(text, pattern.start(), pattern.end()) if m[1]]
    return words, position


def rule_candidates(text):
    start, covered_through = 0, 0
    for line_number, line in enumerate(text.split('\n'), 1):
        line_start = start
        start += len(line) + 1
        if line_start < covered_through or not line.strip() or line.lstrip().startswith('#'):
            continue
        parsed = declaration(text, line_start)
        if parsed is None:
            yield line_number, None, UNCHECKED_RULE_LINES
        else:
            words, covered_through = parsed
            yield line_number, words, RESTRICTIVE_RULE_LINES if words is None else None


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
def read_file(path, source, *, discovered=False, outcome=None):
    reader = Reader(source)
    try:
        content, _, reason = bounded_read(path, open_input, MAX_BYTES, inventory.TOO_LARGE)
        if reason:
            inventory.record(outcome, "skipped", reason)
            reader.gap('Rules input exceeds the 1 MiB size limit.' if reason == inventory.TOO_LARGE
                       else 'Rules input is not a regular file.')
            return [], sorted(reader.gaps)
        text = content.decode('utf-8')
    except FileNotFoundError:
        inventory.record(outcome, "missing")
        if discovered:
            reader.add(['rules'], 'rules file', ['absent'])
        else:
            reader.gap('Selected rules input is missing; its path was withheld.')
        return reader.entries, sorted(reader.gaps)
    except (OSError, ValueError) as error:
        inventory.record(outcome, "skipped", inventory.failure(error))
        reader.gap('Rules input is unreadable, a symlink or invalid UTF-8; raw errors were withheld.')
        return [], sorted(reader.gaps)

    broken = unbalanced_line(text)
    if broken is not None:
        reader.gap(unbalanced_gap(path.name, broken))
    limit = None
    for index, pattern, gap in rule_candidates(text):
        if gap:
            if limit is None or gap == RESTRICTIVE_RULE_LINES:
                limit = gap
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
    if limit:
        reader.gap(limit)
    return reader.entries, sorted(reader.gaps)


def other_files(path, source, sources=None):
    sources = sources or inventory.Inventory()
    directory = path.parents[0]
    try:
        names = os.listdir(directory)
    except FileNotFoundError:
        return []
    except OSError:
        return [f'{source}: The rules directory cannot be listed; '
                'other rules files may exist and were not inspected.']
    gaps, withheld = set(), {}
    number = 0
    for name in names:
        if name in ('.rules', 'default.rules') or not name.endswith('.rules'):
            continue
        label = f"Sibling rules file {number + 1} (name withheld)"
        try:
            mode = (directory / name).lstat().st_mode
        except OSError as error:
            number += 1
            sources.outcome(label, error)
            gaps.add(f'{source}: A rules entry could not be checked to determine whether it is a file.')
        else:
            if stat.S_ISREG(mode):
                number += 1
                gaps.add(f'{source}: Other rules files exist and were not inspected.')
                broken = sibling_line(directory / name, sources.add(label))
                if broken is not None and public_name(name):
                    gaps.add(f'{source}: {unbalanced_gap(name, broken)}')
                elif broken is not None:
                    withheld[broken] = withheld.get(broken, 0) + 1
    for broken, count in withheld.items():
        message = UNBALANCED_WITHHELD_MANY if count > 1 else UNBALANCED_WITHHELD
        gaps.add(f'{source}: {message.format(count=count, position=broken)}')
    return sorted(gaps)


def sibling_line(path, outcome=None):
    try:
        content, _, reason = bounded_read(path, open_input, MAX_BYTES, inventory.TOO_LARGE)
        if reason:
            inventory.record(outcome, "skipped", reason)
            return None
        return unbalanced_line(content.decode('utf-8'))
    except (OSError, ValueError) as error:
        if isinstance(error, FileNotFoundError):
            inventory.record(outcome, "missing")
        else:
            inventory.record(outcome, "skipped", inventory.failure(error))
        return None
