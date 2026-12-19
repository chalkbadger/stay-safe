import os
import re
import stat
from pathlib import Path

from .codex import MAX_BYTES, open_input

INSTRUCTION_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/AGENTS.md")
INSTRUCTION_SOURCE = "instructions-{}"
INSTRUCTION_UNREAD = ("{} should be a regular UTF-8 file of at most 1 MiB, opened without a symbolic link; "
                      "stay-safe didn't read it.")
RECOGNIZED = ("instructions not to push, read `.env` files, edit a folder, delete outside the project or use the "
              "network")
OTHER_INSTRUCTIONS = ("stay-safe read {} only for " + RECOGNIZED + ". It didn't check what else {} Claude to do; "
                      "settings, not instructions, decide what Claude Code does without asking.")

NEGATION = r"(?:never|don't|dont|do not|must not|mustn't|should not|shouldn't|may not|cannot|can't|avoid)"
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
BETWEEN = r"(?:ever|run|use|commit|or|and|git)"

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
ONE_FOLDER = (rf"(?:\./)?({{}}(?!(?:{NOT_NAMES})(?:\s|/|$)){SEGMENT}(?:/{SEGMENT})*)"
              rf"(?:/(?:\s+{FOLDER_WORD}|(?=\s|$|[,;:)]))|\s+{FOLDER_WORD})")
FOLDER_ITEM = ONE_FOLDER.format("")
MORE_FOLDERS = rf"(?:(?:\s*,\s*(?:(?:or|and)\s+)?|\s+(?:or|and)\s+)(?:the\s+)?{FOLDER_ITEM})*"
FOLDER = ONE_FOLDER.format("?P<folder>") + rf"(?P<more>{MORE_FOLDERS})"

DELETE_VERB = r"(?:delete|deleting|remove|removing|rm(?:\s+-\w+)?|erase|erasing|wipe|wiping)"
DELETE_FILLER = r"(?:any|anything|files?|folders?|directories|data|things|stuff|the|of|or)"
PROJECT = (r"(?:(?:the|this|your|our|my)\s+)?(?:project|repo|repository|workspace|working\s+(?:directory|folder|tree)|"
           r"current\s+(?:directory|folder))(?:\s+(?:folder|directory|root))?\b")

NET_VERB = r"(?:use|using|access|accessing|call|calling|reach|contact|connect\s+to|make|making|send|sending)"
NET_FILLER = r"(?:the|any|external|outside|remote|third-party)"
NET_OBJECT = (r"(?:(?:network|internet|web)(?:\s+(?:access|calls?|requests?|connections?))?|"
              r"(?:https?|api|network|web)\s+(?:calls?|requests?)|"
              r"(?:external|outside|remote|third-party)\s+(?:services?|apis?|hosts?|servers?|urls?|endpoints?))")
NET_END = (r"(?=\s*$|\s*[,;:()]|\s+(?:for|during|while|in|at|when|from|or|and|unless|without|until|except|outside|"
           r"inside|here|anymore|again)\b)")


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


class Kind:

    def __init__(self, *wordings, prepare=None, result=bool):
        self.wordings = wordings
        self.prepare = prepare
        self.result = result

    def recognize(self, text):
        if self.prepare:
            text = self.prepare(text)
        matches = [match for sentence in sentences(text) for wording in self.wordings
                   for match in wording.found(sentence)]
        return self.result(matches)


def push_result(matches):
    found = {match[1] for match in matches}
    if not found:
        return None
    return "force-push" if all(re.fullmatch(FORCE_PUSH, push, re.I) for push in found) else "push"


def folders(matches):
    found = set()
    for match in matches:
        found.add(match["folder"])
        found.update(re.findall(FOLDER_ITEM, match["more"], re.I))
    return tuple(sorted(found))


def env_text(text):
    return OTHER_ENV.sub("other-env", text.replace("**/", ""))


KEEP_TO_PROJECT = (CONDITIONAL, ELSEWHERE)
KINDS = {
    "push": Kind(
        Wording(rf"\b{NEGATION}(?:\s+{BETWEEN})*\s+({PUSH})", described=False),
        Wording(rf"\bno\s+({FORCE_PUSH})", described=False),
        Wording(rf"\bask(?:\s+(?:me|us|the|a|user|owner|maintainer|first))*\s+before\s+(?:(?:you|we)\s+)?({PUSH})",
                not_before=re.compile(rf"\b{NEGATION}\W*$", re.I), described=False),
        result=push_result),
    "env": Kind(
        Wording(rf"\b{NEGATION}(?:\s+ever)?\s+{READ_VERB}(?:\s+(?:or|and)\s+{OTHER_VERB})?(?:\s+{ENV_FILLER})*"
                rf"\s+{ENV_FILE}", not_after=KEEP_TO_PROJECT, described=False),
        prepare=env_text),
    "edit": Kind(
        Wording(rf"\b{NEGATION}(?:\s+ever)?\s+{EDIT_VERB}(?:\s+(?:or|and)\s+{EDIT_OTHER})?(?:\s+{EDIT_FILLER})*"
                rf"\s+{FOLDER}", not_after=KEEP_TO_PROJECT),
        result=folders),
    "delete": Kind(
        Wording(rf"\b{NEGATION}(?:\s+ever)?\s+{DELETE_VERB}(?:\s+{DELETE_FILLER})*\s+outside\s+(?:of\s+)?{PROJECT}",
                not_after=(CONDITIONAL,)),
        Wording(rf"\bonly\s+(?:ever\s+)?{DELETE_VERB}(?:\s+{DELETE_FILLER})*\s+(?:in|inside|within|under)\s+{PROJECT}",
                not_after=(CONDITIONAL,))),
    "network": Kind(
        Wording(rf"\b{NEGATION}(?:\s+ever)?\s+{NET_VERB}(?:\s+{NET_FILLER})*\s+{NET_OBJECT}{NET_END}",
                not_after=(CONDITIONAL,))),
}
BREAK = re.compile(r"\n\s*\n|\n\s*(?:[-*+]|\d+[.)]|#+)\s|(?<=[.!?;])\s+")


def sentences(text):
    text = re.sub(r"(?<!\w)_+|_+(?!\w)", " ", text.replace("’", "'").replace("`", " ").replace("*", " "))
    return [re.sub(r"\s+", " ", sentence).strip(" .!?;") for sentence in BREAK.split(text)]


def recognize(text):
    return {name: kind.recognize(text) for name, kind in KINDS.items()}


def push_kind(text):
    return KINDS["push"].recognize(text)


def env_kind(text):
    return KINDS["env"].recognize(text)


def read_instruction(name, folder):
    *parents, leaf = name.split("/")
    descriptors = []
    try:
        directory = None
        for part in parents:
            directory = os.open(Path(folder) / part if directory is None else part,
                                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            descriptors.append(directory)
        fd = open_input(leaf if directory is not None else Path(folder) / leaf, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValueError("not a regular file")
            content = stream.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            raise ValueError("too large")
        return content.decode("utf-8")
    except (OSError, ValueError) as error:
        return error
    finally:
        for descriptor in descriptors:
            os.close(descriptor)


def present(folder):
    try:
        names = set(os.listdir(folder))
    except OSError:
        return []
    if ".claude" in names:
        try:
            names.update(f".claude/{name}" for name in os.listdir(folder / ".claude"))
        except OSError:
            pass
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


def read_instructions(start, project, home):
    read, gaps = [], []
    above_project = project.parents if project is not None else ()
    broad_places = {Path("/"): "`/`"}
    if home is not None:
        broad_places[home / "Downloads"] = "`~/Downloads`"
        broad_places.setdefault(home, "`~`")
    for level, folder in enumerate((start, *start.parents)):
        prefix = "../" * level
        place = None
        if level:
            place = broad_places.get(folder)
            if place is None and folder in above_project:
                place = "a folder above your project"
            names, unchecked = parent_names(folder, home)
            if unchecked:
                gaps.append(f"Instruction files in `{prefix}`: stay-safe couldn't check this folder.")
        else:
            names = present(folder)
        for name in names:
            relative = prefix + name
            text = read_instruction(name, folder)
            if isinstance(text, Exception):
                gaps.append(INSTRUCTION_UNREAD.format(relative))
                read.append((relative, None, place))
            else:
                read.append((relative, recognize(text), place))
    return read, gaps
