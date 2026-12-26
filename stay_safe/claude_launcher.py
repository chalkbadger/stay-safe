import os
from pathlib import Path
import re
import stat
import sys

from .codex import user_home
from .rules import CLAUDE_RELEASE_ADVISORY

ADVISORY_ID = "GHSA-5j29-h97v-84ch"
ADVISORY = f"[{ADVISORY_ID}](https://github.com/anthropics/claude-code/security/advisories/{ADVISORY_ID})"
FIXED = "2.1.129"
UNKNOWN = f"Unknown version. Skipped {ADVISORY_ID} (fixed in {FIXED})."
RELEASE = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")
NATIVE_BIN = Path(".local/bin/claude")
NATIVE_VERSIONS = Path(".local/share/claude/versions")


def first_executable():
    search_path = os.environ.get("PATH")
    if search_path is None:
        return None
    for folder in search_path.split(os.pathsep):
        path = Path(folder) / "claude"
        try:
            if os.access(path, os.X_OK) and stat.S_ISREG(path.stat().st_mode):
                return path.absolute()
        except (FileNotFoundError, NotADirectoryError):
            continue
    return None


def native_version():
    home = user_home()
    if home is None:
        return None
    try:
        launcher = first_executable()
        if launcher != home / NATIVE_BIN:
            return None
        target = launcher.readlink()
        version = target.name
        if not RELEASE.fullmatch(version):
            return None
        version_file = home / NATIVE_VERSIONS / version
        relative_target = Path("..") / NATIVE_VERSIONS.relative_to(".local") / version
        if target in (version_file, relative_target) and stat.S_ISREG(version_file.lstat().st_mode):
            return version
    except (OSError, ValueError):
        return None
    return None


def release_key(version):
    return tuple(map(int, version.split(".")))


def upgrade_advice(version):
    return f"Update Claude Code to `{version}` or later."


def inspect():
    if sys.platform != "darwin" and not sys.platform.startswith("linux"):
        return None, {}, []
    version = native_version()
    if version is None:
        return None, {"launcher_version_note": UNKNOWN}, []
    scope = f"The first executable `claude` on this scan's PATH is a native launcher pointing to `{version}`."
    if release_key(version) >= release_key(FIXED):
        return version, {"launcher_version_status": f"{scope} That release is outside the affected range of {ADVISORY}."}, []
    return version, {}, [{
        "rule": CLAUDE_RELEASE_ADVISORY.id, "entry": "launcher:claude", "configured_evidence": [version],
        "title": CLAUDE_RELEASE_ADVISORY.explanation,
        "explanation": f"{scope} That release falls in the affected range of {ADVISORY}.",
        "incidents": list(CLAUDE_RELEASE_ADVISORY.incidents), "advice": upgrade_advice(FIXED),
    }]
