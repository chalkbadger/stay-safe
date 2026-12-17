import os
import re
import stat
from pathlib import Path

from .codex import MAX_BYTES, open_input

INSTRUCTION_FILES = ("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/AGENTS.md")
INSTRUCTION_SOURCE = "instructions-{}"
INSTRUCTION_UNREAD = ("{} should be a regular UTF-8 file of at most 1 MiB, opened without a symbolic link; "
                      "stay-safe didn't read it.")
OTHER_INSTRUCTIONS = ("stay-safe read {} only for an instruction not to push or not to read `.env` files. It didn't "
                      "check what else {} Claude "
                      "to do; settings, not instructions, decide what Claude Code does without asking.")

NEGATION = r"(?:never|don't|dont|do not|must not|mustn't|should not|shouldn't|may not|cannot|can't|avoid)"
FORCE_PUSH = r"(?:force[- ]?push(?:es|ed|ing)?\b|(?:git\s+)?push(?:es|ing)?\s+(?:--force\S*|-f\b))"
GIT_PUSH = r"git\s+push\b"
PUSH_OBJECT = (r"(?:to\b|any\w*\b|directly\b|upstream\b|origin\b|main\b|master\b|without\b|unless\b|until\b|"
               r"(?:the|your|my|our|any)\s+(?:changes|commits|code|branch\w*|work)\b|changes\b|commits\b|code\b|"
               r"branch\w*\b)")
BARE_PUSH = rf"push(?:es|ing)?(?=\s*$|\s*[,:)]|\s+{PUSH_OBJECT})"
PUSH = rf"(?:{FORCE_PUSH}|{GIT_PUSH}|{BARE_PUSH})"
BETWEEN = r"(?:ever|run|use|commit|or|and|git)"
TOLD_NOT_TO = re.compile(rf"\b{NEGATION}(?:\s+{BETWEEN})*\s+({PUSH})")
NO_FORCE = re.compile(rf"\bno\s+({FORCE_PUSH})")
ASK_FIRST = re.compile(rf"\bask(?:\s+(?:me|us|the|a|user|owner|maintainer|first))*\s+before\s+(?:(?:you|we)\s+)?({PUSH})")
ENV_NEGATION = rf"(?:{NEGATION}|no)"
ENV_BETWEEN = r"(?:ever|or|and|edit|modify|write|change|delete)"
READ_VERB = r"(?:read(?:ing)?|open(?:ing)?|cat|access(?:ing)?|view(?:ing)?|inspect(?:ing)?|look(?:ing)?\s+(?:at|in|inside|into))"
OTHER_VERB = r"(?:edit|modify|write|change|delete|print|show|display|output|copy|log|commit)\w*"
ENV_FILLER = r"(?:the|any|a|your|our|my|from|in|contents|of|values|secrets|keys|variables|file|files|named|called)"
ENV_FILE = r"(?:\.?/)?(?:[\w.-]+/)*\.env(?![\w-]|\.\w)"
TOLD_NOT_TO_READ = re.compile(rf"\b{ENV_NEGATION}(?:\s+{ENV_BETWEEN})*\s+{READ_VERB}(?:\s+(?:or|and)\s+{OTHER_VERB})?"
                              rf"(?:\s+{ENV_FILLER})*\s+{ENV_FILE}")
BREAK = re.compile(r"\n\s*\n|\n\s*(?:[-*+]|\d+[.)]|#+)\s|(?<=[.!?;])\s+")


def sentences(text):
    text = text.replace("’", "'").replace("`", " ").replace("*", " ").replace("_", " ").lower()
    return [re.sub(r"\s+", " ", sentence).strip(" .!?;") for sentence in BREAK.split(text)]


def push_kind(text):
    found = set()
    for sentence in sentences(text):
        found.update(match[1] for match in TOLD_NOT_TO.finditer(sentence))
        found.update(match[1] for match in NO_FORCE.finditer(sentence))
        found.update(match[1] for match in ASK_FIRST.finditer(sentence)
                     if not re.search(rf"\b{NEGATION}\W*$", sentence[:match.start()]))
    if not found:
        return None
    return "force-push" if all(re.fullmatch(FORCE_PUSH, push) for push in found) else "push"


def env_kind(text):
    return any(TOLD_NOT_TO_READ.search(sentence) for sentence in sentences(text))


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
        names = set()
    if ".claude" in names:
        try:
            names.update(f".claude/{name}" for name in os.listdir(Path(folder) / ".claude"))
        except OSError:
            pass
    return [name for name in INSTRUCTION_FILES if name in names]


def read_instructions(folder="."):
    read, gaps = [], []
    for name in present(folder):
        text = read_instruction(name, folder)
        if isinstance(text, Exception):
            gaps.append(INSTRUCTION_UNREAD.format(name))
            continue
        read.append((name, push_kind(text), env_kind(text)))
    return read, gaps
