import os
from pathlib import Path
import re
import stat

OPTION = "--records"
PLACEHOLDER = "FILE"
NAME = "the selected file"
INVALID = f"{OPTION} needs one project-relative path to a file. Use --help.\n"
ONE = f"Select only one file with {OPTION}.\n"
FULL = f"Use the full {OPTION} option.\n"
LINK = "A link is on the selected file's path. Select the file it points to.\n"
MISSING = "The selected file must be an existing regular file in the project.\n"
UNREADABLE = "The selected file's folders couldn't be checked.\n"
NEEDS_ROOT = f"{OPTION} needs Claude Code discovery or --workspace DIR for Codex.\n"
INPUT = "The selected file is also a scan input. Select another file.\n"
ROOTS = f"With Claude Code, {OPTION} needs --workspace to name the folder you run in.\n"
SKIPPED = "The selected file is also a scan input, so stay-safe skipped it."
WILDCARDS = set("*?[]{}")


def spelled_out(argv):
    return any(item == OPTION or item.startswith(OPTION + "=") for item in argv)


def parts(value):
    if (not isinstance(value, str) or not value or value != value.strip() or value.endswith("/")
            or value.startswith(("/", "~")) or "\\" in value or re.match(r"[A-Za-z]:", value)
            or WILDCARDS.intersection(value) or not value.isprintable()):
        return None
    pieces = tuple(value.removeprefix("./").split("/"))
    if any(piece in ("", ".", "..") for piece in pieces):
        return None
    return pieces


def locate(root, pieces):
    path = Path(root)
    for index, piece in enumerate(pieces):
        path = path / piece
        try:
            info = path.lstat()
        except FileNotFoundError:
            return MISSING
        except OSError:
            return UNREADABLE
        if stat.S_ISLNK(info.st_mode) or (os.name == "nt" and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            return LINK
        last = index == len(pieces) - 1
        if not (stat.S_ISREG(info.st_mode) if last else stat.S_ISDIR(info.st_mode)):
            return MISSING
    return None


class SelectedInput(PermissionError):
    pass


class Guard:
    def __init__(self):
        self.target = self.folder = self.name = None
        self.hits = 0

    def set(self, target, folder, name):
        self.target, self.folder, self.name, self.hits = target, folder, name, 0

    def check(self, path, dir_fd=None):
        if self.target is None:
            return
        if dir_fd is not None and not isinstance(dir_fd, int):
            path, dir_fd = Path(dir_fd) / path, None
        try:
            if dir_fd is None:
                info = Path(path).lstat()
                same = (info.st_dev, info.st_ino) == self.target
            else:
                info = os.fstat(dir_fd)
                same = (info.st_dev, info.st_ino) == self.folder and os.fsdecode(path).casefold() == self.name.casefold()
        except OSError:
            return
        if same:
            self.hits += 1
            raise SelectedInput(SKIPPED)


GUARD = Guard()


def identity(path):
    info = Path(path).stat()
    return info.st_dev, info.st_ino


def absolute(path):
    try:
        return Path(path).absolute().parts
    except OSError:
        return None


def _segments(text):
    folder = False
    text = text.rstrip("/") if text not in ("", "/") else text
    if text.endswith("/**"):
        text, folder = text[:-3], True
    pieces = text.split("/") if text else []
    if any(piece in ("", ".", "..") for piece in pieces):
        return None
    return pieces, folder


def _match(pattern, target, folder, directory):
    if pattern is None:
        return None
    pieces, folder = pattern[0], pattern[1] or (folder and directory)
    if not pieces:
        return None
    wild = any(WILDCARDS.intersection(piece) for piece in pieces)
    if len(pieces) > len(target):
        return False
    head = tuple(target[:len(pieces)])
    if not wild:
        if tuple(pieces) == tuple(target):
            return True
        if len(pieces) < len(target) and tuple(pieces) == head:
            return True if folder else None
        lowered = [piece.casefold() for piece in pieces]
        if lowered == [piece.casefold() for piece in (target if len(pieces) == len(target) else head)]:
            return None
        return False
    if any(set("[]{}").intersection(piece) for piece in pieces):
        return None
    return None if _wildcard_hit(pieces, target, folder) else False


def glob_match(name, pattern):
    expression = "".join("[^/]*" if char == "*" else "[^/]" if char == "?" else re.escape(char) for char in pattern)
    return re.fullmatch(expression, name, re.IGNORECASE) is not None


def _wildcard_hit(pieces, target, folder):
    if "**" in pieces:
        last = pieces[-1] if pieces[-1] != "**" else "*"
        return any(glob_match(piece, last) for piece in target[-1:])
    candidates = [tuple(target)] + ([tuple(target[:size]) for size in range(1, len(target))] if folder else [])
    return any(len(candidate) == len(pieces) and all(glob_match(name, piece) for name, piece in zip(candidate, pieces))
               for candidate in candidates)


def covers(text, *, kind, base, target, home):
    if text is None:
        return True
    if not isinstance(text, str) or text != text.strip() or "\\" in text or text.startswith("!"):
        return None
    directory = kind == "sandbox"
    if text.startswith("//"):
        anchor, rest = ("/",), text[2:]
    elif text.startswith("~/"):
        if home is None:
            return None
        anchor, rest = home, text[2:]
    elif text.startswith("/") and kind == "sandbox":
        anchor, rest = ("/",), text[1:]
    elif text == "~":
        return None if home is None else (tuple(home) == tuple(target[:len(home)]) and len(target) > len(home)) or None
    else:
        if base is None:
            return None
        rest = text.removeprefix("/") if kind == "rule" else text
        if kind == "rule" and not text.startswith(("/", "./")) and "/" not in text.rstrip("/"):
            name = text.rstrip("/")
            inside = tuple(target[:len(base)]) == tuple(base) and len(target) > len(base)
            if not inside or not name:
                return False
            if WILDCARDS.intersection(name):
                hit = any(glob_match(piece, name) for piece in target[len(base):])
                return None if hit else False
            if name == target[-1]:
                return True
            folders = [piece.casefold() for piece in target[len(base):]]
            return None if name.casefold() in folders else False
        anchor, rest = base, rest.removeprefix("./")
    anchor = tuple(anchor)
    if tuple(target[:len(anchor)]) != anchor:
        return False if not rest.startswith("**") else None
    if rest in ("", "**"):
        return True if len(target) > len(anchor) else False
    return _match(_segments(rest), target[len(anchor):], True, directory)
