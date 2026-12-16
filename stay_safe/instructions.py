import os
import re
import stat
from pathlib import Path

from .codex import MAX_BYTES, open_input

INSTRUCTION_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/AGENTS.md")
INSTRUCTION_SOURCE = "instructions-{}"
INSTRUCTION_UNREAD = ("{} should be a regular UTF-8 file of at most 1 MiB, opened without a symbolic link; "
                      "stay-safe didn't read it.")
OTHER_INSTRUCTIONS = ("Instruction files in this project were read only for instructions not to push; "
                      "other instructions in them were not checked.")

NEGATION = r"(?:never|don't|dont|do not|must not|mustn't|should not|shouldn't|may not|cannot|can't|avoid)"
FORCE_PUSH = r"(?:force[- ]?push(?:es|ed|ing)?\b|(?:git\s+)?push(?:es|ing)?\s+(?:--force\S*|-f\b))"
GIT_PUSH = r"git\s+push\b"
PUSH_OBJECT = (r"(?:to\b|any\w*\b|directly\b|upstream\b|origin\b|main\b|master\b|without\b|unless\b|until\b|"
               r"(?:the|your|my|our|any)\s+(?:changes|commits|code|branch\w*|work)\b|changes\b|commits\b|code\b|"
               r"branch\w*\b)")
BARE_PUSH = rf"push(?:es|ing)?(?=\s*$|\s*[,:)]|\s+{PUSH_OBJECT})"
PUSH = rf"(?:{FORCE_PUSH}|{GIT_PUSH}|{BARE_PUSH})"
REVERSED = {"forget", "fail", "neglect", "hesitate", "skip", "omit", "miss", "ask"}
TOLD_NOT_TO = re.compile(rf"\b{NEGATION}\b((?:\W+\w+){{0,4}}?)\W+({PUSH})")
NO_FORCE = re.compile(rf"\bno\s+({FORCE_PUSH})")
ASK_FIRST = re.compile(rf"\bask\b(?:\W+\w+){{0,3}}?\W+before\W+(?:\w+\W+){{0,2}}?({PUSH})")
BREAK = re.compile(r"\n\s*\n|\n\s*(?:[-*+]|\d+[.)]|#+)\s|(?<=[.!?;])\s+")


def push_kind(text):
    """Return "push", "force-push" or None for an instruction not to push, by fixed patterns."""
    text = text.replace("’", "'").replace("`", " ").replace("*", " ").replace("_", " ").lower()
    found = set()
    for sentence in BREAK.split(text):
        sentence = re.sub(r"\s+", " ", sentence).strip(" .!?;")
        for match in TOLD_NOT_TO.finditer(sentence):
            if not REVERSED.intersection(match[1].split()):
                found.add(match[2])
        found.update(match[1] for match in NO_FORCE.finditer(sentence))
        found.update(match[1] for match in ASK_FIRST.finditer(sentence)
                     if not re.search(rf"\b{NEGATION}\W*$", sentence[:match.start()]))
    if not found:
        return None
    return "force-push" if all(re.fullmatch(FORCE_PUSH, push) for push in found) else "push"


def read_instruction(name, folder):
    """Read one instruction file under folder without following a symbolic link anywhere in name."""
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
    """List the instruction file names in folder, without opening any file."""
    try:
        names = set(os.listdir(folder))
    except OSError:
        names = set()
    if ".claude" in names:
        try:
            names.update(f".claude/{name}" for name in os.listdir(Path(folder) / ".claude"))
        except OSError:
            pass
    return [name for name in INSTRUCTION_FILES if name in names]


def read_instructions(folder="."):
    """Return (name, kind) for each instruction file read, and a gap for each one that couldn't be."""
    read, gaps = [], []
    for name in present(folder):
        text = read_instruction(name, folder)
        if isinstance(text, Exception):
            gaps.append(INSTRUCTION_UNREAD.format(name))
            continue
        read.append((name, push_kind(text)))
    if read:
        gaps.append(OTHER_INSTRUCTIONS)
    return read, gaps
