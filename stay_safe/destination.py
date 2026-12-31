import hashlib
import ipaddress
import json
import os
import re
import stat
import sys
from pathlib import Path
from urllib.parse import urlsplit

from . import fix_files
from .claude import GATEWAY_ENDPOINTS
from .codex import MAX_BYTES, bounded_descriptor, invalid_json_constant, open_input, user_home
from .short_report import command_without_options, gateway_screen


STORE = ".stay-safe-destinations"
SETTINGS = Path(".claude", "settings.json")
LABEL = ".claude/settings.json"
NAME = "ANTHROPIC_BASE_URL"
FORMAT = 1
PORTS = {"http": 80, "https": 443}
FIELDS = {"format", "salt", "settings", "origin"}
DNS_LABEL = re.compile(r"(?!-)[a-z0-9-]{1,63}(?<!-)")

USAGE = "Use destination, destination save or destination delete, without other options or paths.\n"
PLATFORM = "Saved destination reviews need Linux or macOS."
SCOPE = (f"This compares {NAME} in this project's {LABEL} only.\n"
         "User, local and managed settings, --settings and your shell can also set it.")
ADDED = ["This project now sets a model address. It set none at your saved review."]
CHANGED = ["The project's model destination changed since your saved review."]
SAME = ["This project's model destination is the same as at your saved review.",
        "Only scheme, host and port were compared. The rest of the address can differ."]
SAME_NONE = ["This project sets no model address, as at your saved review."]
REMOVED = ["This project no longer sets a model address. It set one at your saved review."]
UNAVAILABLE = "Comparison unavailable: "
NO_REVIEW = "there is no saved review for this project."
STORE_FAILED = "the saved review failed its safety checks."
MISSING = f"{LABEL} is missing."
UNREADABLE = f"{LABEL} couldn't be read as a JSON object."
VALUE = f"{NAME} isn't an http(s) address with a host."
LOCATION = "run this from the project folder."
OTHER = f"{LABEL} sets another model address name."
LINKED = ".claude is a link to another folder."
REFUSED = "the private review folder or file failed its safety checks."

ABSENT, NONE, ORIGIN, UNKNOWN = "absent", "none", "origin", "unknown"


class Location(ValueError):
    pass


def valid_host(host):
    if ":" in host:
        try:
            return "%" not in host and bool(ipaddress.IPv6Address(host))
        except ValueError:
            return False
    try:
        name = host.encode("idna").decode("ascii")
    except UnicodeError:
        return False
    labels = name.removesuffix(".").split(".")
    return len(name) <= 253 and all(DNS_LABEL.fullmatch(label) for label in labels)


def origin(value):
    if (not isinstance(value, str) or not value or not value.isprintable() or "\\" in value
            or any(character.isspace() for character in value)):
        return None
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return None
    host = parts.hostname
    if parts.scheme not in PORTS or not host or not valid_host(host):
        return None
    if ":" in host:
        host = f"[{host}]"
    return f"{parts.scheme}://{host}:{PORTS[parts.scheme] if port is None else port}"


def parsed(fd):
    raw, _, reason = bounded_descriptor(fd, MAX_BYTES)
    if reason:
        raise ValueError
    data = json.loads(raw.decode("utf-8"), parse_constant=invalid_json_constant)
    if not isinstance(data, dict):
        raise ValueError
    return data


def project():
    linked = False
    try:
        linked = stat.S_ISLNK(SETTINGS.parent.lstat().st_mode)
        if linked:
            data = parsed(open_input(SETTINGS))
        else:
            with fix_files.directory(None, SETTINGS.parent) as folder:
                data = parsed(open_input(SETTINGS.name, dir_fd=folder))
    except FileNotFoundError:
        return (UNKNOWN, LINKED, []) if linked else (ABSENT, None, [])
    except (OSError, ValueError, RecursionError):
        return UNKNOWN, LINKED if linked else UNREADABLE, []
    table = data.get("env", {})
    if not isinstance(table, dict):
        return UNKNOWN, LINKED if linked else UNREADABLE, []
    names = sorted(GATEWAY_ENDPOINTS.intersection(table))
    if linked:
        return UNKNOWN, LINKED, names
    if any(name != NAME for name in names):
        return UNKNOWN, OTHER, names
    if NAME not in table:
        return NONE, None, names
    found = origin(table[NAME])
    if found is None:
        return UNKNOWN, VALUE, names
    return ORIGIN, found, names


def checkout():
    return Path(".").resolve(strict=True)


def review_name(folder):
    return hashlib.sha256(os.fsencode(folder)).hexdigest() + ".json"


def check_location(folder):
    home = user_home()
    if home is None:
        raise ValueError
    try:
        account = home.resolve()
    except (OSError, RuntimeError):
        raise ValueError
    store = account / STORE
    if folder == account or folder in account.parents or folder == store or store in folder.parents:
        raise Location


def open_store(account, create):
    if create:
        try:
            os.mkdir(STORE, 0o700, dir_fd=account)
        except FileExistsError:
            pass
    return fix_files.directory(account, STORE, private=True)


def digest(salt, value):
    return hashlib.sha256(bytes.fromhex(salt) + value.encode("utf-8")).hexdigest()


def is_hex(value, length):
    return isinstance(value, str) and len(value) == length and all(c in "0123456789abcdef" for c in value)


def load(fd, name):
    record = json.loads(fix_files.read(fd, name, private=True)[0].decode("utf-8"))
    if (not isinstance(record, dict) or set(record) != FIELDS or type(record["format"]) is not int
            or record["format"] != FORMAT or not is_hex(record["salt"], 32)
            or not isinstance(record["settings"], bool)
            or record["origin"] is not None and (not is_hex(record["origin"], 64) or not record["settings"])):
        raise ValueError
    return record


def compare_states(record, state, value):
    if state == UNKNOWN:
        return 2, [UNAVAILABLE + value]
    if state == ABSENT:
        return (2, [UNAVAILABLE + MISSING]) if record["settings"] else (0, SAME_NONE)
    if state == NONE:
        return (0, SAME_NONE) if record["origin"] is None else (3, REMOVED)
    if record["origin"] is None:
        return 3, ADDED
    return (0, SAME) if digest(record["salt"], value) == record["origin"] else (3, CHANGED)


def saved_review(folder):
    with fix_files.recovery_folder(folder) as account, open_store(account, False) as fd:
        return load(fd, review_name(folder))


def compare():
    state, value, names = project()
    try:
        folder = checkout()
        check_location(folder)
        record = saved_review(folder)
    except Location:
        status, lines = 2, [UNAVAILABLE + LOCATION]
    except FileNotFoundError:
        status, lines = 2, [UNAVAILABLE + NO_REVIEW]
    except (OSError, ValueError, RecursionError):
        status, lines = 2, [UNAVAILABLE + STORE_FAILED]
    else:
        status, lines = compare_states(record, state, value)
    lines = [*lines, "", SCOPE]
    if names:
        warning = gateway_screen([(LABEL, "Claude", True, names)], [])
        while warning and not warning[-1]:
            warning.pop()
        lines += ["", *warning]
    command = command_without_options()
    lines += ["", f"Save or replace your review: {command} destination save",
              f"Delete your review: {command} destination delete"]
    print("\n".join(lines))
    return status


def refuse(verb, reason):
    sys.stderr.write(f"Not {verb}: {reason}\n")
    return 1


def save():
    state, value, _ = project()
    if state == UNKNOWN:
        return refuse("saved", value)
    salt = os.urandom(16).hex()
    record = {"format": FORMAT, "salt": salt, "settings": state != ABSENT,
              "origin": digest(salt, value) if state == ORIGIN else None}
    raw = json.dumps(record, sort_keys=True).encode("utf-8") + b"\n"
    try:
        folder = checkout()
        check_location(folder)
        name = review_name(folder)
        with fix_files.recovery_folder(folder) as account, open_store(account, True) as fd:
            try:
                fix_files.read(fd, name, private=True)
            except FileNotFoundError:
                pass
            stage = f"{name}.{os.urandom(8).hex()}.tmp"
            try:
                fix_files.create(fd, stage, raw)
                os.replace(stage, name, src_dir_fd=fd, dst_dir_fd=fd)
            except FileExistsError:
                raise
            except BaseException:
                try:
                    os.unlink(stage, dir_fd=fd)
                except FileNotFoundError:
                    pass
                raise
            try:
                os.fsync(fd)
            except OSError:
                pass
    except Location:
        return refuse("saved", LOCATION)
    except (OSError, ValueError, RecursionError):
        return refuse("saved", REFUSED)
    command = command_without_options()
    print("Saved a private review of this project's model destination. No address is kept.")
    print(f"Compare later: {command} destination")
    print(f"Delete it: {command} destination delete")
    return 0


def delete():
    try:
        folder = checkout()
        check_location(folder)
        name = review_name(folder)
        with fix_files.recovery_folder(folder) as account, open_store(account, False) as fd:
            fix_files.read(fd, name, private=True)
            os.unlink(name, dir_fd=fd)
            try:
                os.fsync(fd)
            except OSError:
                pass
    except Location:
        return refuse("deleted", LOCATION)
    except FileNotFoundError:
        print("There is no saved review for this project.")
        return 0
    except (OSError, ValueError, RecursionError):
        return refuse("deleted", REFUSED)
    print("Deleted the saved review for this project.")
    return 0


def destination(args):
    if args not in ([], ["save"], ["delete"]):
        sys.stderr.write(USAGE)
        return 1
    if sys.platform not in ("linux", "darwin"):
        print(PLATFORM)
        return 1
    if not args:
        return compare()
    return save() if args == ["save"] else delete()
