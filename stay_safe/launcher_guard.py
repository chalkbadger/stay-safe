import os
from pathlib import Path
import stat
import sys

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


def regular_candidate(home, relative):
    try:
        for component in reversed(relative.parents):
            if component.parts and not stat.S_ISDIR((home / component).lstat().st_mode):
                return False
        return stat.S_ISREG((home / relative).lstat().st_mode)
    except (OSError, ValueError):
        return False


def guard_file(home):
    if not regular_candidate(home, INSTALL / NAME):
        return False
    folders = []
    try:
        directory = open_folder(home)
        folders.append(directory)
        for component in INSTALL.parts:
            directory = open_folder(component, directory)
            folders.append(directory)
        mode = folder_entry_metadata(NAME, directory).st_mode
        return stat.S_ISREG(mode) and bool(mode & 0o111)
    except (OSError, ValueError):
        return False
    finally:
        for folder in reversed(folders):
            close_folder(folder)


def shell_marker(content, assignment):
    in_block = matching_path = False
    for line in content.split("\n"):
        if line == START:
            in_block, matching_path = True, False
        elif line == END:
            if in_block and matching_path:
                return True
            in_block = False
        elif in_block and line == assignment:
            matching_path = True
    return False


def startup_marker(home):
    shims = home / INSTALL / "shims"
    assignment = f'export PATH="{shims}:$PATH"'
    shell_files = SHELL_FILES + MAC_SHELL_FILES if sys.platform == "darwin" else SHELL_FILES
    for name in shell_files:
        if not regular_candidate(home, Path(name)):
            continue
        content = read_instruction(name, home)
        if isinstance(content, str) and shell_marker(content, assignment):
            return True
    if not regular_candidate(home, Path(FISH_FILE)):
        return False
    content = read_instruction(FISH_FILE, home)
    return isinstance(content, str) and f"fish_add_path --move --path {shims}" in content.split("\n")


def observation():
    if os.name != "posix":
        return None
    home = user_home()
    if home is None or not home.is_absolute():
        return None
    markers = []
    if guard_file(home):
        markers.append("guard file")
    if startup_marker(home):
        markers.append("startup marker")
    if markers:
        return f"{NAME}: {' and '.join(markers)} found. Launch handling was not checked."
    return None
