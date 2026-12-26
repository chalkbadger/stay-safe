import os
from pathlib import Path
import stat
import sys

from . import inventory
from .claude import close_folder, folder_entry_metadata, open_folder
from .codex import user_home
from .instructions import read_instruction


NAME = "agent-launch-guard"
INSTALL = Path(".local", "share", NAME)
START = "# >>> agent-launch-guard >>>"
END = "# <<< agent-launch-guard <<<"
SHELL_FILES = (".bashrc", ".zshrc", ".profile")
MAC_SHELL_FILES = (".zprofile", ".bash_profile")
FISH_FILE = ".config/fish/conf.d/agent-launch-guard.fish"
LOCAL_SETUP = "local setup"
STARTUP_LINE = (
    r"""case ":$PATH:" in *":{shims}:"*) PATH=$(printf %s "$PATH" | tr ':' '\n' | """
    """grep -vxF '{shims}' | paste -sd: -);; esac; export PATH="{shims}:$PATH" """
).rstrip()


def regular_candidate(home, relative):
    try:
        for component in reversed(relative.parents):
            if component.parts and not stat.S_ISDIR((home / component).lstat().st_mode):
                raise ValueError("marker parent is not a regular directory")
        if not stat.S_ISREG((home / relative).lstat().st_mode):
            raise ValueError("marker is not a regular file")
        return True
    except FileNotFoundError:
        return False


def guard_file(home):
    if not regular_candidate(home, INSTALL / NAME):
        return None
    folders = []
    try:
        directory = open_folder(home)
        folders.append(directory)
        for component in INSTALL.parts:
            directory = open_folder(component, directory)
            folders.append(directory)
        mode = folder_entry_metadata(NAME, directory).st_mode
        if not stat.S_ISREG(mode):
            raise ValueError("guard is not a regular file")
        return bool(mode & 0o111)
    finally:
        for folder in reversed(folders):
            close_folder(folder)


def shell_marker(content, startup_line):
    in_block = matching_path = False
    for line in content.split("\n"):
        if line == START:
            in_block, matching_path = True, False
        elif line == END:
            if in_block and matching_path:
                return True
            in_block = False
        elif in_block and line == startup_line:
            matching_path = True
    return False


def startup_marker(home, name, sources):
    if not regular_candidate(home, Path(name)):
        sources.add(f"~/{name}", "missing")
        return False
    content = read_instruction(name, home)
    if isinstance(content, Exception):
        raise content
    sources.add(f"~/{name}")
    shims = home / INSTALL / "shims"
    if name == FISH_FILE:
        return f"fish_add_path --move --path {shims}" in content.split("\n")
    return shell_marker(content, STARTUP_LINE.format(shims=shims))


def inspect(sources=None):
    sources = sources or inventory.Inventory()
    if os.name != "posix":
        return None, None
    home = user_home()
    if home is None or not home.is_absolute():
        return None, None
    markers, unchecked = [], []
    try:
        guard = guard_file(home)
        if guard is None:
            sources.add(f"~/{INSTALL}/{NAME}", "missing")
        else:
            sources.skipped(f"~/{INSTALL}/{NAME}", "Only file metadata was checked.")
        if guard:
            markers.append("guard file")
    except (OSError, ValueError):
        sources.skipped(f"~/{INSTALL}/{NAME}", "Could not verify the guard file.")
        unchecked.append(INSTALL / NAME)
    shell_files = SHELL_FILES + MAC_SHELL_FILES if sys.platform == "darwin" else SHELL_FILES
    startup_found = False
    for name in (*shell_files, FISH_FILE):
        try:
            if startup_marker(home, name, sources):
                startup_found = True
        except (OSError, ValueError) as error:
            sources.outcome(f"~/{name}", error)
            unchecked.append(name)
    if startup_found:
        markers.append("startup marker")
    note = None
    if markers:
        observation = f"{NAME}: {' and '.join(markers)} found. Launch handling was not checked."
        note = {"id": "local-setup:launcher-guard", "name": "launcher guard", "source": LOCAL_SETUP,
                "kind": "setup note", "observations": [observation]}
    gap = None
    if unchecked:
        paths = ", ".join(f"`~/{name}`" for name in unchecked)
        gap = f"Launcher guard markers: Could not check {paths}."
    return note, gap
