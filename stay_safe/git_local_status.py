import os
from pathlib import Path
import re
import stat

from .git_objects import metadata
from .repo_locations import index_entries
from .provenance import valid_ref


LOCAL = ".claude/settings.local.json"
LIMIT = 256 * 1024
UNKNOWN_INDEX = "unknown index"
UNKNOWN_IGNORE = "unknown ignore"


def optional(path, limit):
    try:
        if path.resolve() != path:
            raise ValueError
        return metadata(path, limit, single_link=True)
    except FileNotFoundError:
        return b""


def config_value(value):
    quoted = escaped = False
    for i, char in enumerate(value):
        if escaped:
            if char not in 'bnt"\\':
                raise ValueError
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == '"':
            quoted = not quoted
        elif not quoted and char in "#;":
            return value[:i].strip()
    if quoted or escaped:
        raise ValueError
    return value.strip()


TRUE = ("true", "on", "yes", "1")
FALSE = ("false", "off", "no", "0")
BOOL = TRUE + FALSE
CONFIG_VALUES = {
    "core." + key: BOOL for key in ("ignorecase", "filemode", "trustctime", "symlinks", "precomposeunicode",
                                    "protectntfs", "protecthfs", "ignorestat", "untrackedcache")
}
CONFIG_VALUES.update({
    "core.bare": FALSE, "core.sparsecheckout": FALSE, "core.fsmonitor": FALSE,
    "core.repositoryformatversion": ("0", "1"), "core.logallrefupdates": (*BOOL, "always"),
    "core.autocrlf": (*BOOL, "input"), "core.safecrlf": (*BOOL, "warn"),
    "core.checkstat": ("default", "minimal"), "extensions.worktreeconfig": BOOL,
    "extensions.objectformat": ("sha1", "sha256"), "index.version": ("2", "3", "4"),
    "index.sparse": FALSE,
})


def config_options(path):
    section = ""
    options = {}
    for raw in optional(path, LIMIT).decode("utf-8-sig").split("\n"):
        line = raw.strip()
        if "\0" in raw:
            raise ValueError
        if not line or line[0] in "#;":
            continue
        if line.startswith("["):
            header = re.fullmatch(r'\[([\w.-]+)(?:\s+"(?:[^"\\]|\\.)*")?\]\s*(?:[#;].*)?', line)
            if not header:
                raise ValueError
            section = header[1].lower()
            if section in ("include", "includeif") or section.startswith("includeif."):
                raise ValueError
            if '"' in line.split("]", 1)[0]:
                section = "subsection"
            continue
        key, separator, value = line.partition("=")
        key = key.strip().lower()
        if not section or not re.fullmatch("[a-z][a-z0-9-]*", key) or line.endswith("\\"):
            raise ValueError
        value = config_value(value) if separator else "true"
        if section in ("core", "extensions", "index", "feature", "advice"):
            name = section + "." + key
            if value.startswith('"') and value.endswith('"'):
                value = value[1:-1]
            if name == "core.excludesfile":
                if not value or any(c in value for c in '"\\#;'):
                    raise ValueError
            elif value.lower() not in (BOOL if section in ("feature", "advice") else CONFIG_VALUES.get(name, ())):
                raise ValueError
            options[name] = value
    return options


def git_options(common, gitdir):
    if any(k in os.environ for k in ("GIT_CONFIG", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM",
                                     "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT")):
        raise ValueError
    if not os.environ.get("HOME"):
        raise ValueError
    home = Path.home().resolve(strict=True)
    xdg = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
    if not xdg.is_absolute():
        raise ValueError
    options = {}
    if os.environ.get("GIT_CONFIG_NOSYSTEM", "").lower() not in ("1", "true", "yes", "on"):
        for name in ("/etc/gitconfig", "/usr/local/etc/gitconfig", "/opt/homebrew/etc/gitconfig",
                     "/usr/etc/gitconfig", "/Applications/Xcode.app/Contents/Developer/usr/etc/gitconfig",
                     "/Library/Developer/CommandLineTools/usr/etc/gitconfig"):
            if Path(name).is_file():
                raise ValueError
    for path in (xdg / "git/config", home / ".gitconfig", common / "config"):
        options.update(config_options(path))
    if options.get("extensions.worktreeconfig", "").lower() in TRUE:
        options.update(config_options(gitdir / "config.worktree"))
    fold = options.get("core.ignorecase", "false").lower() in TRUE
    excludes = xdg / "git/ignore"
    if "core.excludesfile" in options:
        value = options["core.excludesfile"]
        named = home / value[2:] if value.startswith("~/") else Path(value)
        if named not in (excludes, home / ".gitignore_global", home / ".gitignore",
                         home / ".gitignore-global", home / ".config/git/ignore"):
            excludes = None
        else:
            excludes = named
    return fold, excludes


def matches(pattern, name, budget):
    if pattern.startswith("**/"):
        pattern = pattern[3:]
        name = "/".join(name.split("/")[-(pattern.count("/") + 1):])
    if not pattern.isascii() or not name.isascii() or any(c in pattern for c in "[\\") or "**" in pattern:
        return None
    if len(pattern) > 512 or len(name) > 2048:
        return None
    budget[0] -= len(pattern) + 1
    if "*" in pattern or "?" in pattern:
        budget[0] -= len(pattern) * len(name)
    if budget[0] < 0:
        raise ValueError
    if "*" not in pattern and "?" not in pattern:
        return pattern == name
    pat = pattern.split("/")
    parts = name.split("/")
    if len(pat) != len(parts):
        return False
    for expr, part in zip(pat, parts):
        positions = {0}
        for char in expr:
            if not positions:
                break
            if char == "*":
                positions = set(range(min(positions), len(part) + 1))
            else:
                positions = {i + 1 for i in positions if i < len(part) and (char == "?" or char == part[i])}
        if len(part) not in positions:
            return False
    return True


def rules(path):
    try:
        if path is None:
            return None
        lines = optional(path, LIMIT).decode("utf-8-sig").split("\n")
        if len(lines) > 4096 or any("\0" in line for line in lines):
            return None
        return [line.rstrip("\r").rstrip(" ") for line in lines if line and line[0] != "#"]
    except (OSError, ValueError, RuntimeError):
        return None


def apply_rules(lines, name, directory, fold, state, budget):
    if lines is None:
        return None
    for pattern in lines:
        budget[0] -= 1
        if budget[0] < 0:
            raise ValueError
        negative = pattern.startswith("!")
        pattern = pattern[int(negative):]
        if pattern.endswith("/"):
            if not directory:
                continue
            pattern = pattern[:-1]
        if not pattern:
            continue
        anchored = "/" in pattern
        subject = name if anchored else name.rsplit("/", 1)[-1]
        pattern = pattern.removeprefix("/")
        if not pattern.isascii() or not subject.isascii():
            matched = None
        else:
            matched = matches(pattern.lower() if fold else pattern, subject.lower() if fold else subject, budget)
        if matched is None:
            state = None
        elif matched:
            state = not negative
    return state


def ignored(root, parts, common, fold, excludes):
    budget = [1000000]
    layers = [(0, rules(excludes)), (0, rules(common / "info/exclude"))]
    parent = False
    folder = root
    for i, part in enumerate(parts):
        layers.append((i, rules(folder / ".gitignore")))
        directory = i + 1 < len(parts)
        state = False
        for offset, lines in layers:
            state = apply_rules(lines, "/".join(parts[offset:i + 1]), directory, fold, state, budget)
        if state is True:
            return True
        if state is None:
            parent = None
        folder = folder / part
    return None if parent is None else False


def status(root, gitdir, common, folder):
    try:
        if any(k in os.environ for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                                         "GIT_OBJECT_DIRECTORY", "GIT_CEILING_DIRECTORIES")):
            return UNKNOWN_INDEX
        path = folder / LOCAL
        parts = path.relative_to(root).parts
        if len(parts) > 32 or path.resolve(strict=True) != path or not stat.S_ISREG(path.lstat().st_mode):
            return UNKNOWN_INDEX
        head = optional(gitdir / "HEAD", 8192).removesuffix(b"\n")
        if not ((head.startswith(b"ref: ") and valid_ref(os.fsdecode(head[5:])))
                or re.fullmatch(b"[0-9a-f]{40}(?:[0-9a-f]{24})?", head)):
            return UNKNOWN_INDEX
        if not (common / "objects").is_dir() or not (common / "refs").is_dir():
            return UNKNOWN_INDEX
        try:
            fold, excludes = git_options(common, gitdir)
        except (OSError, ValueError, RuntimeError):
            return "unknown config"
        name = os.fsencode("/".join(parts))
        ancestors = {os.fsencode("/".join(parts[:i])) for i in range(1, len(parts))}
        ignore_files = {os.fsencode("/".join((*parts[:i], ".gitignore"))) for i in range(len(parts))}
        index_path = gitdir / "index"
        try:
            index_path.lstat()
        except FileNotFoundError:
            entries = {}
        else:
            wanted = {p.lower() if fold else p for p in (name, *ancestors, *ignore_files)}
            entries = index_entries(optional(index_path, 64 * 1024 * 1024), wanted, fold=fold)
        if name in entries:
            return "tracked"
        for indexed, (_, _, extended, _) in entries.items():
            if indexed not in ignore_files:
                return UNKNOWN_INDEX
            if extended & 0x4000:
                return UNKNOWN_IGNORE
    except (OSError, ValueError, IndexError, RuntimeError):
        return UNKNOWN_INDEX
    try:
        answer = ignored(root, parts, common, fold, excludes)
    except ValueError:
        return UNKNOWN_IGNORE
    return UNKNOWN_IGNORE if answer is None else ("ignored" if answer else "eligible")
