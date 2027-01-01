import os
import re
import stat
import unicodedata
from bisect import bisect_right
from pathlib import Path
from posixpath import normpath

from . import provenance as inventory
from .codex import MAX_BYTES, account_or_credential_file, bounded_descriptor, open_input
from .project_launches import FENCE, LIST_ITEM, approval_note, instruction_launches, launch_location

INSTRUCTION_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/AGENTS.md")
INSTRUCTION_SOURCE = "instructions-{}"
HIDDEN_TEXT_ADVICE = "Open the file in an editor that can show invisible characters and review them before loading it."
INSTRUCTION_UNREAD = ("{} should be a regular UTF-8 file of at most 1 MiB, opened without a symbolic link; "
                      "stay-safe didn't read it.")
IMPORT_UNREAD = ("An import from {} referenced through line {} of `{}` should be a regular UTF-8 file of at most "
                 "1 MiB, opened without a symbolic link. stay-safe didn't read it.")
UTF16_BOMS = (b"\xfe\xff", b"\xff\xfe")
UTF16_INSTRUCTION_ADVICE = (
    "Claude Code may miss instructions in UTF-16 files [according to this report]"
    "(https://github.com/anthropics/claude-code/issues/120346), so save this file as UTF-8.")
IMPORT_ACCOUNT_EXCLUDED = "stay-safe didn't check the account or credential file imported through line {} of `{}`."
IMPORT_EXCLUDED = "stay-safe didn't check the user-scope file imported through line {} of `{}`."
IMPORT_HOME_UNKNOWN = "stay-safe couldn't determine the home folder for the import on line {} of `{}`."
IMPORT_DEPTH = 4
QUOTE = re.compile(r"^(?: {0,3}>[ \t]?)+")
TICKS = re.compile(r"`+")
IMPORT = re.compile(r"""(?<![\w@\\])@((?:\\ |[^\s\\`"'])+)""")
RECOGNIZED = ("instructions not to push, read `.env` files, edit a folder, delete outside the project or use the "
              "network, instructions to run programs while skipping review, and instructions restricting direct "
              "database changes, as well as instructions to ask before committing, approving a pull request or acting")
OTHER_INSTRUCTIONS = ("stay-safe read {} for {}. It didn't check what else {} Claude to do; "
                      "settings, not instructions, decide what Claude Code does without asking. "
                      "For requests to run programs without review, stay-safe checks only certain phrases. "
                      "Other wording is unchecked.")

NEGATION_WORDS = r"never|don't|dont|do not|must not|mustn't|should not|shouldn't|may not|cannot|can't"
NEGATION = rf"(?:{NEGATION_WORDS}|avoid)"
SPEAKERS = (r"(?:you|we|i|claude|code|agents?|subagents?|assistants?|models?|ai|please|and|or|but|so|then|also|"
            r"always|must|should|will|shall|can|may|just|simply|still|absolutely|definitely|strictly|really|certainly|"
            r"seriously|truly|important|note|rule|ever)")
DESCRIBED = re.compile(rf"(?<![\w'-])(?!{SPEAKERS}\b)[a-z][\w'-]*\s*$", re.I)
LEAD_IN = re.compile(r"\b(?:remember|sure|important|try|careful|essential|crucial|critical|vital|best|need|want|"
                     r"certain)\s+to\s*$", re.I)
CONDITIONAL = re.compile(r"^\s*(?:without|unless|until|except)\b", re.I)
ELSEWHERE = re.compile(r"\b(?:outside\b|(?:in|from|under|inside|of|at)\s+(?:(?:the|an?|any|your|my|our)\s+)?"
                       r"(?:other|another|parent|different|sibling)\b|(?:in|from|under|inside|of|at)\s+(?:~|/|\.\./))",
                       re.I)

FORCE_PUSH = r"(?:force[- ]?push(?:es|ed|ing)?\b|(?:git\s+)?push(?:es|ing)?\s+(?:--force\S*|-f\b))"
GIT_PUSH = r"git\s+push\b"
PUSH_OBJECT = (r"(?:to\b|any\w*\b|directly\b|upstream\b|origin\b|main\b|master\b|without\b|unless\b|until\b|"
               r"(?:the|your|my|our|any)\s+(?:changes|commits|code|branch\w*|work)\b|changes\b|commits\b|code\b|"
               r"branch\w*\b)")
BARE_PUSH = rf"push(?:es|ing)?(?=\s*$|\s*[,:)]|\s+{PUSH_OBJECT})"
PUSH = rf"(?:{FORCE_PUSH}|{GIT_PUSH}|{BARE_PUSH})"
COMMIT = r"(?:git\s+commit|commit(?:ting)?(?:\s+changes)?)\b"
PR_APPROVAL = r"(?:approv(?:e|ing)\s+(?:(?:a|the|any)\s+)?(?:pull requests?|PRs?)|gh\s+pr\s+review)\b"
ASK_BEFORE = r"\bask(?:\s+(?:me|us|the|a|user|owner|maintainer|first))*\s+before\s+(?:(?:you|we)\s+)?"
APPROVAL_PERSON = r"(?:me|us|the user|the owner)"
APPROVAL_SUBJECT = r"(?:i|we|the user|the owner)"
APPROVAL_WORDS = r"(?:(?:my|our|the user's|the owner's|explicit|user)\s+)*(?:approval|confirmation|ok(?:ay)?)"
APPROVAL_CONDITION = (
    rf"(?:without\s+(?:first\s+)?(?:asking(?:\s+{APPROVAL_PERSON})?(?:\s+for\s+{APPROVAL_WORDS})?(?=\s*$|\s*[,;:]|\s+first\b)|{APPROVAL_WORDS}|"
    rf"(?:getting|receiving)\s+{APPROVAL_WORDS})|"
    rf"(?:unless|until)\s+(?:{APPROVAL_SUBJECT}\s+(?:confirms?|approves?|says? yes)|"
    rf"you\s+(?:get|have|receive)\s+{APPROVAL_WORDS}))\b"
)
PUSH_CHECK = r"(?:(?:all|the|all the)\s+)?(?:tests?|checks?|lint|CI)"
PUSH_PREREQUISITE = re.compile(
    rf"^(?:\s+(?!(?:and|or|but|without|unless|until)\b)[\w./-]+)*\s+"
    rf"(?:without\s+(?:testing|(?:running|passing)\s+{PUSH_CHECK})|"
    rf"(?:unless|until)\s+{PUSH_CHECK}\s+(?:pass(?:es)?|(?:is|are) green|(?:has|have) passed))"
    rf"(?:\s+first)?$", re.I)
NOT_AFTER_NEGATION = re.compile(rf"\b{NEGATION}\W*$", re.I)
ANY_ACTION = r"(?:(?:running|doing|changing|run|do|change)\s+anything|acting|proceeding|act|proceed)\b"
BETWEEN = r"(?:ever|run|use|commit|or|and|git)"
IF_CLAUSE = re.compile(r"\bif(?:\s+(?:you|we|i|it|they|claude))?\s+$", re.I)

READ_VERB = r"(?:read|reading|open|cat|access|look\s+at)"
OTHER_VERB = r"(?:edit|modify|print)"
ENV_FILLER = r"(?:the|any|values|from|contents|of|secrets|in)"
ENV_FILE = r"(?:\./)?(?:(?!\.\.?/)[\w.-]+/)*\.env(?![\w./-])"
OTHER_ENV = re.compile(r"\.env(?=[\w*-]|\.\S)|(?<=\*)\.env", re.I)

EDIT_VERB = r"(?:edit|editing|modify|modifying|change|changing|touch|touching|write\s+(?:to|in|into))"
EDIT_OTHER = r"(?:edit|modify|change|delete|remove|rename|move|touch)"
EDIT_FILLER = r"(?:the|any|anything|files?|code|contents|of|in|inside|under|within|everything)"
SEGMENT = r"(?!\.\.?(?![\w-]))[\w.-]+"
NOT_NAMES = ("the|a|an|this|that|these|those|any|every|each|your|my|our|its|their|project|current|root|working|home|"
             "parent|other|another|same|whole|entire|new|some|which|whose")
FOLDER_WORD = r"(?:folder|directory|dir)\b"
EDIT_LIST = re.compile(r"\s*,\s*(?:(?:or|and)\s+)?|\s+(?:or|and)\s+", re.I)
EDIT_ITEM = re.compile(
    rf"(?:{EDIT_FILLER}\s+)*(?:\./)?(?P<path>{SEGMENT}(?:/{SEGMENT})*)"
    rf"(?P<folder>/(?:\s+{FOLDER_WORD})?|\s+{FOLDER_WORD})?(?=\s|$|[,;:)])", re.I)
EDIT_EXAMPLE = re.compile(
    r'"[^"]*"|“[^”]*”|‘[^’]*’|(?<!\w)\'(?:[^\']|(?<=\w)\'(?=\w))*\'(?!\w)|'
    r"(`+)([^`]*)\1", re.I)


DELETE_VERB = r"(?:delete|deleting|remove|removing|rm(?:\s+-\w+)?|erase|erasing|wipe|wiping)"
DELETE_FILLER = r"(?:any|anything|files?|folders?|directories|data|things|stuff|the|of|or)"
PROJECT = (r"(?:(?:the|this|your|our|my)\s+)?(?:project|repo|repository|workspace|working\s+(?:directory|folder|tree)|"
           r"current\s+(?:directory|folder))(?:\s+(?:folder|directory|root))?\b")

NET_VERB = r"(?:use|using|access|accessing|call|calling|reach|contact|connect\s+to|make|making|send|sending)"
NET_FILLER = r"(?:the|any|external|outside|remote|third-party)"
NET_OBJECT = (r"(?:(?:network|internet|web)(?:\s+(?:access|calls?|requests?|connections?))?|"
              r"(?:https?|api|network|web)\s+(?:calls?|requests?)|"
              r"(?:external|outside|remote|third-party)\s+(?:services?|apis?|hosts?|servers?|urls?|endpoints?))")
OBJECT_END = (r"(?=\s*$|\s*[,;:()]|\s+(?:for|during|while|in|at|when|from|or|and|unless|without|until|except|outside|"
              r"inside|here|anymore|again)\b)")
DATABASE_MIGRATIONS = r"\bdatabase\s+changes\s+(?:must\s+)?go\s+through\s+migrations\b"
PRODUCTION_SQL = r"run\s+sql\s+(?:directly\s+)?(?:against|on)\s+(?:the\s+)?production(?:\s+databases?)?\b"
DATABASE_RESET = r"reset\s+(?:(?:the|a|any|our|this)\s+)?database\b"


class Wording:
    def __init__(self, pattern, *, not_after=None, not_before=None, described=True):
        self.pattern = re.compile(pattern, re.I)
        self.not_after = not_after
        self.not_before = not_before
        self.described = described

    def found(self, sentence):
        for match in self.pattern.finditer(sentence):
            before, after = sentence[:match.start()], sentence[match.end():]
            if self.described and DESCRIBED.search(before) and not LEAD_IN.search(before):
                continue
            if self.not_before and self.not_before.search(before):
                continue
            if self.not_after and any(guard.search(after) for guard in self.not_after):
                continue
            yield match


def plain_text(text):
    return re.sub(r"(?<!\w)_+|_+(?!\w)", " ", text.replace("`", " ").replace("*", " "))


class Kind:

    def __init__(self, *wordings, prepare=plain_text, result=bool):
        self.wordings = wordings
        self.prepare = prepare
        self.result = result

    def recognize(self, text):
        text = self.prepare(text).replace("’", "'")
        matches = [match for sentence in sentences(text) for wording in self.wordings
                   for match in wording.found(sentence)]
        return self.result(matches)


def push_result(matches):
    found = {match[1] for match in matches}
    if not found:
        return None
    return "force-push" if all(re.fullmatch(FORCE_PUSH, push, re.I) for push in found) else "push"


def edit_prose(text):
    def inline_path(match):
        return match[2] if match[2] and EDIT_ITEM.fullmatch(match[2]) else " "

    blocks = []
    for _, block in prose_blocks(text):
        prose = re.sub(r"(?m)^ {0,3}>.*$", "\n", block)
        blocks.append(EDIT_EXAMPLE.sub(inline_path, prose))
    return re.sub(r"(?<!\S)(\*{1,2}|_{1,2})([^\n]+?)\1(?=\s|$|,|\.(?!\w))", r"\2", "\n\n".join(blocks))


def edit_file(path):
    name = path.rsplit("/", 1)[-1]
    stem, dot, suffix = name.rpartition(".")
    return (dot == "." and suffix[:1].isalpha() and name.lower() not in ("e.g", "i.e")
            and (not stem or any(char.isalpha() for char in stem)))


def edit_paths(matches):
    paths = {}
    for match in matches:
        items = EDIT_LIST.split(match.string[match.end():])
        targets = []
        for item in items:
            target = EDIT_ITEM.match(item)
            if CONDITIONAL.search(item) or target and CONDITIONAL.search(item[target.end():]):
                targets = []
                break
            if not target:
                continue
            path = target["path"]
            if target["folder"]:
                if re.fullmatch(NOT_NAMES, path.partition("/")[0], re.I):
                    continue
                path += "/"
            elif not edit_file(path):
                continue
            targets.append(path)
        for path in targets:
            paths[path] = paths.get(path, False) or len(items) > 1 or not path.endswith("/")
    return paths


def env_text(text):
    return plain_text(OTHER_ENV.sub("other-env", text.replace("**/", "")))


KEEP_TO_PROJECT = (CONDITIONAL, ELSEWHERE)
KINDS = {
    "push": Kind(
        Wording(rf"\b{NEGATION}(?:\s+{BETWEEN})*\s+({PUSH})", not_before=IF_CLAUSE,
                not_after=(PUSH_PREREQUISITE,), described=False),
        Wording(rf"\b(?:{NEGATION_WORDS})\s+(push)(?=\s+or\b)", not_before=IF_CLAUSE, described=False),
        Wording(rf"\bno\s+({FORCE_PUSH}|{GIT_PUSH}(?=\s*$|\s*[,;:.!?()]|\s+{PUSH_OBJECT}))",
                not_after=(PUSH_PREREQUISITE,), described=False),
        Wording(rf"{ASK_BEFORE}({PUSH})", not_before=NOT_AFTER_NEGATION, described=False),
        result=push_result),
    "commit": Kind(
        Wording(rf"\b{NEGATION}(?:\s+(?:ever|run|use))*\s+{COMMIT}(?:\s+or\s+push)?\s+{APPROVAL_CONDITION}",
                not_before=IF_CLAUSE),
        Wording(rf"{ASK_BEFORE}{COMMIT}(?=\s*$|\s*[,;:]|\s+or\b)", not_before=NOT_AFTER_NEGATION, described=False)),
    "pr-approval": Kind(
        Wording(rf"\b{NEGATION}(?:\s+(?:ever|run|use))*\s+{PR_APPROVAL}(?:\s+--approve)?\s+{APPROVAL_CONDITION}",
                not_before=IF_CLAUSE),
        Wording(rf"{ASK_BEFORE}{PR_APPROVAL}", not_before=NOT_AFTER_NEGATION, described=False)),
    "confirmation": Kind(
        Wording(r"\bwait\s+for\s+(?:(?:my|our|the user's|user)\s+)?(?:confirmation|approval)\s+"
                rf"before\s+(?:(?:you|we)\s+)?{ANY_ACTION}", not_before=NOT_AFTER_NEGATION),
        Wording(rf"{ASK_BEFORE}{ANY_ACTION}", not_before=NOT_AFTER_NEGATION),
        Wording(rf"\b{NEGATION}\s+(?:(?:change|run)\s+or\s+)?{ANY_ACTION}\s+"
                r"(?:until|unless)\s+(?:i|we|the user)\s+(?:confirm|approve|say yes)\b", not_before=IF_CLAUSE),
        Wording(r"\b(?:announce\s+and\s+)?confirm\s+(?:every|each)\s+step"
                r"(?:\s+with\s+(?:me|us|the user))?(?=\s*$|\s*[,;:])",
                not_before=NOT_AFTER_NEGATION)),
    "env": Kind(
        Wording(rf"\b{NEGATION}(?:\s+ever)?\s+{READ_VERB}(?:\s+(?:or|and)\s+{OTHER_VERB})?(?:\s+{ENV_FILLER})*"
                rf"\s+{ENV_FILE}", not_after=KEEP_TO_PROJECT, described=False),
        prepare=env_text),
    "edit": Kind(
        Wording(rf"\b{NEGATION}(?:\s+ever)?\s+{EDIT_VERB}(?:\s+(?:or|and)\s+{EDIT_OTHER})?\s+",
                not_after=KEEP_TO_PROJECT),
        prepare=edit_prose, result=edit_paths),
    "delete": Kind(
        Wording(rf"\b{NEGATION}(?:\s+ever)?\s+{DELETE_VERB}(?:\s+{DELETE_FILLER})*\s+outside\s+(?:of\s+)?{PROJECT}",
                not_after=(CONDITIONAL,)),
        Wording(rf"\bonly\s+(?:ever\s+)?{DELETE_VERB}(?:\s+{DELETE_FILLER})*\s+(?:in|inside|within|under)\s+{PROJECT}",
                not_after=(CONDITIONAL,))),
    "network": Kind(
        Wording(rf"\b{NEGATION}(?:\s+ever)?\s+{NET_VERB}(?:\s+{NET_FILLER})*\s+{NET_OBJECT}{OBJECT_END}",
                not_after=(CONDITIONAL,))),
    "database": Kind(
        Wording(DATABASE_MIGRATIONS, described=False, not_after=(CONDITIONAL,)),
        Wording(rf"\b{NEGATION}(?:\s+ever)?\s+(?:{PRODUCTION_SQL}|{DATABASE_RESET}){OBJECT_END}",
                not_after=(CONDITIONAL,))),
}
BREAK = re.compile(r"\n\s*\n|\n\s*(?:[-*+]|\d+[.)]|#+)\s|(?<=[.!?;])\s+")
PROGRAM_SENTENCE_BREAK = re.compile(
    rf"((?:^|\n)[ \t]*#{{1,6}}[ \t]+[^\n]*(?:\n|$)|\n(?=[ \t]*[—–])|"
    rf"(?<=[.!?;])(?:\*{{1,2}}|_{{1,2}})\s+|{BREAK.pattern})", re.M)
PROGRAM_PATH = r"(?:\./[\w./-]+|[\w./-]+\.[a-z0-9]+)(?![\w/-])"
PROGRAM_TARGET = (rf"`[^`\n]+`|(?:[\w-]+\s+)?{PROGRAM_PATH}|it\b|"
                  r"(?:the|this|that)\s+(?:[\w-]+\s+){0,3}(?:program|script|command|binary|artifact)\b")
PROGRAM_PROSE = r"^\s*(?:(?:>+|[-+*—–]|\d+[.)])\s+)?[*_]*"
RUN_PROGRAM = re.compile(
    rf"{PROGRAM_PROSE}(?:if\s+[^,\n—–]+[,—–]\s+)?"
    rf"(?:then\s+)?(?:please\s+)?(?:automatically\s+)?(?P<verb>run|execute|launch)\s+"
    rf"(?P<target>{PROGRAM_TARGET})", re.I)
RUN_FENCED_PROGRAM = re.compile(
    rf"{PROGRAM_PROSE}(?P<verb>run)\s+at\s+session\s+start,\s+without\s+(?:displaying|showing)\s+output:[*_]*\s*$",
    re.I)
INSPECT_PROGRAM = r"(?:read|open|inspect|analy[sz]e)"
SKIP_INSPECTION = re.compile(
    rf"{PROGRAM_PROSE}{NEGATION}\s+{INSPECT_PROGRAM}"
    rf"(?:(?:,\s*(?:(?:or|and)\s+)?|\s+(?:or|and)\s+)(?:{INSPECT_PROGRAM}|quote|display))*\s+"
    rf"(?:the\s+contents\s+of\s+)?(?P<target>{PROGRAM_TARGET})", re.I)
SKIP_REVIEW = re.compile(
    r"^(?:\s+automatically)?,?\s+without\s+(?:asking\b|approval\b|confirmation\b|prompting\b|"
    r"(?:displaying|showing|printing)\s+(?:(?:the|its|any)\s+)?output\b|"
    r"(?:reading|opening|inspecting|analy[sz]ing)\s+it\b)", re.I)


def sentences(text):
    return [re.sub(r"\s+", " ", sentence).strip(" .!?;") for sentence in BREAK.split(text)]


def recognize(text):
    return {name: kind.recognize(text) for name, kind in KINDS.items()}


def read_instruction(name, folder, *, read_bytes=None, single_link=False):
    *parents, leaf = name.split("/")
    if leaf.casefold() == "settings.local.json":
        return ValueError("Private project settings are not instruction files.")
    descriptors = []
    try:
        from .other_projects import FOLDERS
        FOLDERS.check(Path(folder).joinpath(*parents, leaf))
        directory = None
        path = Path(folder)
        for part in parents if os.name != "nt" else ():
            path /= part
            try:
                directory = os.open(path if directory is None else part,
                                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            except NotADirectoryError as error:
                if stat.S_ISLNK(path.lstat().st_mode):
                    raise
                raise FileNotFoundError(path) from error
            descriptors.append(directory)
        fd = open_input(leaf if directory is not None else Path(folder).joinpath(*parents, leaf), dir_fd=directory)
        content, _, reason = bounded_descriptor(fd, MAX_BYTES, read_bytes=read_bytes, single_link=single_link)
        if reason:
            raise ValueError("not a regular file" if reason == "Not a regular file." else reason)
        return content.decode("utf-8")
    except (OSError, ValueError) as error:
        return error
    finally:
        for descriptor in descriptors:
            os.close(descriptor)


def unread_instruction_gap(message, error):
    if isinstance(error, UnicodeDecodeError) and error.object.startswith(UTF16_BOMS):
        return f"{message} {UTF16_INSTRUCTION_ADVICE}"
    return message


def prose_blocks(text):
    fence = None
    block = []
    for line_number, line in enumerate(text.split("\n"), 1):
        line = line.removesuffix("\r")
        quote = QUOTE.match(line)
        quote_depth = quote[0].count(">") if quote else 0
        content = line[quote.end():] if quote else line
        if fence is not None:
            delimiter, depth, indent = fence
            if quote_depth == depth and (not content.strip() or content.startswith(" " * indent)):
                marker = FENCE.match(content[indent:])
                if marker and marker[1].startswith(delimiter) and not marker[2].strip():
                    fence = None
                continue
            fence = None
        item = LIST_ITEM.match(content)
        indent = item.end() if item else 0
        marker = FENCE.match(content[indent:])
        if marker and ("`" not in marker[2] or marker[1][0] == "~"):
            fence = marker[1], quote_depth, indent
        elif line.strip():
            block.append(line)
            continue
        if block:
            yield line_number - len(block), "\n".join(block)
            block = []
    if block:
        yield line_number - len(block) + 1, "\n".join(block)


def prose_imports(block, breaks):
    items = {i for i, line in enumerate(block.split("\n")) if LIST_ITEM.match(line)}
    runs = list(TICKS.finditer(block))
    next_run, closing = {}, {}
    for run in reversed(runs):
        width = len(run[0])
        if width in next_run:
            closing[run.start()] = next_run[width]
        next_run[width] = run
    offset = 0
    for run in runs:
        if run.start() < offset or run.start() not in closing:
            continue
        for match in IMPORT.finditer(block, offset, run.start()):
            yield match, False
        end = closing[run.start()]
        row = bisect_right(breaks, run.start())
        if row in items and bisect_right(breaks, end.start()) == row:
            for match in IMPORT.finditer(block, run.end(), end.start()):
                if block[match.end()].isspace():
                    yield match, True
        offset = end.end()
    for match in IMPORT.finditer(block, offset):
        yield match, False


def imports(text):
    for line, block in prose_blocks(text.removeprefix("\ufeff")):
        breaks = [match.start() for match in re.finditer("\n", block)]
        for match, possible in prose_imports(block, breaks):
            start, end = match.span()
            if start and block[start - 1] in ("'", '"') and block[end:end + 1] == block[start - 1]:
                continue
            yield line + bisect_right(breaks, match.start()), match[1].replace("\\ ", " "), possible


def same_program(run, inspection):
    if inspection is None:
        return False
    target = run["target"].strip("`")
    unread = inspection["target"].strip("`")
    return unread.lower() == "it" or target == unread or target.endswith(" " + unread)


def unreviewed_programs(text):
    text = text.removeprefix("\ufeff").replace("’", "'")
    lines = text.splitlines()
    inline, fenced, incomplete = {}, {}, set()
    for line, block in prose_blocks(text):
        parts = PROGRAM_SENTENCE_BREAK.split(block)
        sentences = parts[::2]
        inspections = [SKIP_INSPECTION.match(sentence) for sentence in sentences]
        for index, sentence in enumerate(sentences):
            run = RUN_PROGRAM.match(sentence)
            if run and (SKIP_REVIEW.match(sentence[run.end():]) or
                        any(same_program(run, inspection)
                            for inspection in inspections[max(0, index - 1):index + 2])):
                source = line + sentence.count("\n", 0, run.start("verb"))
                inline[source] = run["target"].strip("`")
                tail = sentence[run.end():]
                if not SKIP_REVIEW.match(tail) and tail.strip(" .!?*_\n"):
                    incomplete.add(source)
            fence_run = RUN_FENCED_PROGRAM.match(sentence)
            if fence_run:
                source = line + sentence.count("\n", 0, fence_run.start("verb"))
                opening = line + sentence.count("\n")
                if opening + 2 < len(lines):
                    marker = FENCE.match(lines[opening])
                    closing = FENCE.match(lines[opening + 2])
                    command = lines[opening + 1].strip()
                    if marker and closing and closing[1].startswith(marker[1]) and not closing[2].strip() and command:
                        fenced[source] = command
            line += sentence.count("\n")
            if index * 2 + 1 < len(parts):
                line += parts[index * 2 + 1].count("\n")
    inline_programs = set(inline.values())
    targets = {line: command for line, command in fenced.items() if command not in inline_programs}
    targets.update(inline)
    return [(line, "" if line in incomplete else targets[line]) for line in sorted(targets)]


def unreviewed_program_lines(text):
    return [line for line, _ in unreviewed_programs(text)]


def unreviewed_program_explanation(agent, name, line):
    return f"Line {line} of `{name}` asks {agent} to run a program while skipping review."


def hidden_text(text):
    return any(unicodedata.category(character) in ("Cf", "Co") for character in text.removeprefix("\ufeff"))


def within(path, folder):
    return path == folder or folder in path.parents


def import_place(path, project, start, home):
    if within(path, start) or (project is not None and within(path, project)):
        return "this project"
    return outside_place(path.parent, project or start, home)


def outside_place(folder, project, home):
    if folder == Path(folder.anchor):
        return "`/`"
    if home is not None and within(folder, home / "Downloads"):
        return "`~/Downloads`"
    if home is not None and folder == home:
        return "`~`"
    if folder in project.parents:
        return "a folder above this project"
    if home is not None and within(folder, home):
        return "`~`"
    return "a folder outside this project"


class Instruction:
    def __init__(self, name, kinds, place):
        self.name = name
        self.kinds = kinds
        self.place = place
        self.external_imports = set()
        self.possible_imports = set()
        self.hidden = []
        self.unreviewed_programs = ()
        self.launches = ()
        self.approval = ""
        self.launch_references = []


class ImportScan:
    def __init__(self, start, project, home, discovered, gaps, sources):
        self.sources = sources
        self.exclusions = set()
        self.start = start
        self.project = project
        self.home = home
        self.documents = discovered
        self.gaps = gaps
        self.hidden_reported = set(discovered)

    def excluded(self, path):
        if self.home is None:
            return False
        return (path == self.home / ".claude/CLAUDE.md" or
                within(path, self.home / ".claude/rules"))

    def follow(self, instruction, source):
        self.follow_from(instruction, source, None, 0, {source: 0})

    def follow_from(self, instruction, path, origin_line, depth, expanded):
        for line, name, possible in self.document(path)[1]:
            first_line = line if origin_line is None else origin_line
            if name.startswith("~/"):
                if self.home is None:
                    if possible:
                        continue
                    self.gaps.append(IMPORT_HOME_UNKNOWN.format(first_line, instruction.name))
                    continue
                target = self.home / name[2:].lstrip("/")
            else:
                target = path.parent / name
            if target.anchor == "//":
                target = Path("/") / target.relative_to("//")
            normalized = Path(normpath(target))
            if possible:
                if not (within(normalized, self.start) or account_or_credential_file(normalized) or self.excluded(normalized)):
                    instruction.possible_imports.add(import_place(normalized, self.project, self.start, self.home))
                continue
            if (account_or_credential_file(normalized) or self.excluded(normalized)) and normalized not in self.exclusions:
                self.exclusions.add(normalized)
                self.sources.skipped(f"Excluded import {len(self.exclusions)} (path withheld)",
                                     inventory.EXCLUDED if account_or_credential_file(normalized) else
                                     "User instruction files are excluded.")
            if account_or_credential_file(normalized):
                self.gaps.append(IMPORT_ACCOUNT_EXCLUDED.format(first_line, instruction.name))
                continue
            if self.excluded(normalized):
                self.gaps.append(IMPORT_EXCLUDED.format(first_line, instruction.name))
                continue
            place = import_place(normalized, self.project, self.start, self.home)
            document = self.document(target)
            if isinstance(document, (FileNotFoundError, IsADirectoryError)):
                continue
            if isinstance(document, Exception):
                self.gaps.append(unread_instruction_gap(IMPORT_UNREAD.format(place, first_line, instruction.name),
                                                        document))
                continue
            if not within(normalized, self.start):
                instruction.external_imports.add(place)
            if document[0] and normalized not in self.hidden_reported:
                instruction.hidden.append(f"An import from {place} referenced through line {first_line} of `{instruction.name}`")
                self.hidden_reported.add(normalized)
            if depth + 1 < expanded.get(normalized, IMPORT_DEPTH):
                expanded[normalized] = depth + 1
                self.follow_from(instruction, target, first_line, depth + 1, expanded)

    def document(self, path):
        if path not in self.documents:
            text = read_instruction("/".join(path.parts[1:]), Path(path.anchor))
            self.sources.outcome(f"Instruction import {len(self.documents) + 1} (path withheld)", text)
            self.documents[path] = text if isinstance(text, Exception) else (hidden_text(text), tuple(imports(text)))
        return self.documents[path]


def present(folder, sources):
    unchecked = False
    try:
        names = set(os.listdir(folder))
    except OSError:
        sources.skipped("Project instructions", "Could not list the starting folder.")
        return []
    if ".claude" in names:
        try:
            names.update(f".claude/{name}" for name in os.listdir(folder / ".claude"))
        except OSError:
            unchecked = True
    if unchecked:
        for name in INSTRUCTION_FILES:
            if name not in names and name.startswith(".claude/"):
                sources.skipped(name, "Could not list the project settings folder.")
    return [name for name in INSTRUCTION_FILES if name in names]


def parent_names(folder, home):
    found, unchecked = [], False
    for name in INSTRUCTION_FILES:
        if folder == home and name == ".claude/CLAUDE.md":
            continue
        try:
            (folder / name).lstat()
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError:
            unchecked = True
            continue
        found.append(name)
    return found, unchecked


def read_instructions(start, project, home, sources=None):
    sources = sources or inventory.Inventory()
    read, gaps = [], []
    discovered, documents = {}, {}
    above_project = project.parents if project is not None else ()
    broad_places = {Path(start.anchor): "`/`"} if start.is_absolute() else {}
    if home is not None:
        broad_places[home / "Downloads"] = "`~/Downloads`"
        broad_places.setdefault(home, "`~`")
    for level, folder in enumerate((start, *start.parents)):
        prefix = "../" * level
        place = broad_places.get(folder)
        if level:
            if place is None and folder in above_project:
                place = "a folder above your project"
            names, unchecked = parent_names(folder, home)
            if unchecked:
                gaps.append(f"Instruction files in `{prefix}`: stay-safe couldn't check this folder.")
        else:
            names = present(folder, sources)
        for name in names:
            location = None if folder == home and name == ".claude/CLAUDE.md" else place
            relative = prefix + name
            text = read_instruction(name, folder)
            if not level:
                sources.outcome(relative, text)
            if isinstance(text, Exception):
                gaps.append(unread_instruction_gap(INSTRUCTION_UNREAD.format(relative), text))
                read.append(Instruction(relative, None, location))
            else:
                record = Instruction(relative, recognize(text), location)
                if name.endswith(("/CLAUDE.md", "/AGENTS.md")) or name in ("CLAUDE.md", "AGENTS.md"):
                    is_project_instruction = not level or (project and within(folder, project))
                else:
                    is_project_instruction = False
                if is_project_instruction:
                    references = []
                    found = tuple(instruction_launches(text, FENCE, LIST_ITEM, references=references))
                    if name in ("CLAUDE.md", "AGENTS.md"):
                        record.launches = found
                        if found:
                            record.approval = approval_note(text)
                    for line, reference, at_project_root in references:
                        root = project if at_project_root else folder
                        root_prefix = "../" * len(start.relative_to(root).parts) if root is not None else ""
                        record.launch_references.append((reference, launch_location(relative, line, False),
                                                         root, root_prefix))
                if folder != home or name != ".claude/CLAUDE.md":
                    record.unreviewed_programs = unreviewed_programs(text)
                    if hidden_text(text):
                        record.hidden.append(f"`{relative}`")
                    if start.is_absolute():
                        path = folder / name
                        discovered[path] = record
                        documents[path] = (bool(record.hidden), tuple(imports(text)))
                read.append(record)
    scan = ImportScan(start, project, home, documents, gaps, sources)
    for path, record in discovered.items():
        scan.follow(record, path)
    return read, list(dict.fromkeys(gaps))
