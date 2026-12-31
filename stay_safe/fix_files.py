import ctypes
import errno
import hashlib
import json
import os
import sys
import time
from contextlib import contextmanager

from .claude_report_opening import BACKUP
from .codex import MAX_BYTES, bounded_descriptor, open_input, user_home
from .fix_json import asks, check_home, edit, parse


TARGET = "settings.json"
PREFIX = ".stay-safe-fix-"
CHANGED = "changed during confirmation. Review it again before retrying."


class Refusal(ValueError):
    pass


class WriteStatus:
    installed = False


class UnconfirmedWrite(RuntimeError):
    pass


@contextmanager
def directory(parent, name, private=False):
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY, dir_fd=parent)
    try:
        info = os.fstat(fd)
        if private and (info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise ValueError
        yield fd
    finally:
        os.close(fd)


def identity(info):
    return info.st_dev, info.st_ino


def check_folder(home, fd):
    info = os.fstat(fd)
    check_home(home)
    if (identity(home.lstat()) != identity(info) or info.st_uid != os.getuid()
            or info.st_mode & 0o022):
        raise ValueError


def read(fd, name, private=False):
    try:
        raw, info, reason = bounded_descriptor(open_input(name, dir_fd=fd), MAX_BYTES, single_link=True, check_size=True)
    except ValueError:
        if name == TARGET:
            raise Refusal("has multiple hard links. This command only edits a single regular file.")
        raise
    except OSError as error:
        if name == TARGET and error.errno == errno.ELOOP:
            raise Refusal("is a link. This command only edits a regular file.")
        if name == TARGET and isinstance(error, PermissionError):
            raise Refusal("is unreadable.")
        raise
    if (reason or info.st_size != len(raw) or info.st_uid != os.getuid() or not info.st_mode & 0o400
            or private and info.st_mode & 0o077):
        raise ValueError
    return raw, identity(info), info.st_mode, info.st_mtime_ns, info.st_ctime_ns


def snapshot(fd):
    try:
        current = read(fd, TARGET)
    except FileNotFoundError:
        return None
    if not current[2] & 0o200:
        raise Refusal("is read-only.")
    try:
        parse(current[0])
    except (ValueError, RecursionError):
        raise Refusal("has invalid JSON, duplicate keys or an invalid permissions setting.")
    return current


def create(fd, name, raw):
    handle = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
    with os.fdopen(handle, "wb") as stream:
        if stream.write(raw) != len(raw):
            raise OSError
        stream.flush()
        os.fsync(stream.fileno())
    result = read(fd, name, private=True)
    if result[0] != raw:
        raise ValueError
    return result


def move(folder, backup, stage, target, absent):
    if sys.platform == "darwin":
        rename = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True).renameatx_np
        flags = 4 if absent else 2
    elif sys.platform == "linux":
        rename = ctypes.CDLL(None, use_errno=True).renameat2
        flags = 1 if absent else 2
    else:
        raise ValueError
    if rename(backup, stage.encode(), folder, target.encode(), flags):
        raise OSError(ctypes.get_errno(), "Atomic settings rename failed")


def exchange(folder, backup, stage, absent):
    move(folder, backup, stage, TARGET, absent)


def unchanged(folder, original):
    try:
        if snapshot(folder) == original:
            return
    except (OSError, ValueError):
        pass
    raise Refusal(CHANGED)


def install(home, folder, backup, original, updated, status, plan=None):
    stage = "replacement" if plan is not None else f"undo-{original[1][0]}-{original[1][1]}-{time.time_ns()}"
    ready = create(backup, stage, updated)
    if plan is not None:
        record = {"plan": hashlib.sha256(plan).hexdigest()}
        publish_verified(backup, backup, "ready", json.dumps(record).encode())
    else:
        os.fsync(backup)
    os.fsync(folder)
    check_folder(home, folder)
    if read(backup, stage, private=True) != ready:
        raise ValueError
    unchanged(folder, original)
    try:
        exchange(folder, backup, stage, original is None)
    except KeyboardInterrupt:
        raise UnconfirmedWrite
    except (FileNotFoundError, FileExistsError):
        raise Refusal(CHANGED)
    try:
        if original:
            try:
                if read(backup, stage)[:4] != original[:4]:
                    raise ValueError
            except (ValueError, OSError):
                if read(folder, TARGET)[:4] == ready[:4]:
                    exchange(folder, backup, stage, False)
                    raise Refusal(CHANGED)
                raise UnconfirmedWrite
        os.fsync(backup)
        os.fsync(folder)
        status.installed = True
    except Refusal:
        raise
    except (OSError, KeyboardInterrupt, ValueError):
        raise UnconfirmedWrite


@contextmanager
def recovery_folder(home):
    account = user_home()
    if (account is None or not account.is_absolute() or account.resolve() != account
            or account == home or home in account.parents):
        raise ValueError
    with directory(None, account) as fd:
        info = os.fstat(fd)
        if info.st_uid != os.getuid() or info.st_mode & 0o022:
            raise ValueError
        yield fd


def backup_name(original, suffix=""):
    stem = BACKUP.removeprefix("~/").removesuffix(".json")
    return stem + suffix + (".json" if original else ".absent")


def publish_verified(folder, backup, filename, raw, fallback=None):
    try:
        create(backup, "backup.tmp", raw)
        try:
            move(folder, backup, "backup.tmp", filename, True)
        except FileExistsError:
            if fallback is None:
                raise
            filename = fallback
            move(folder, backup, "backup.tmp", filename, True)
    except (OSError, ValueError, KeyboardInterrupt, AttributeError):
        try:
            os.unlink("backup.tmp", dir_fd=backup)
        except FileNotFoundError:
            pass
        raise
    os.fsync(folder)
    return filename


def publish_backup(account, backup, original, stamp):
    raw = original[0] if original else b""
    return publish_verified(account, backup, backup_name(original), raw, backup_name(original, "-" + stamp))


def save(home, original, rules, status):
    updated = edit(original[0] if original else None, rules)
    if not home.is_dir() and not original:
        os.mkdir(home, 0o700)
    with directory(None, home) as folder, recovery_folder(home) as account:
        check_folder(home, folder)
        unchanged(folder, original)
        stamp = str(time.time_ns())
        name = PREFIX + stamp
        os.mkdir(name, 0o700, dir_fd=account)
        with directory(account, name, private=True) as backup:
            filename = publish_backup(account, backup, original, stamp)
            print(f"Private backup: ~/{filename}", flush=True)
            plan = json.dumps({"rules": rules, "before": original[1] if original else None,
                               "target": str(home), "backup": filename}).encode()
            create(backup, "plan", plan)
            install(home, folder, backup, original, updated, status, plan)


def pending(account, home, backup, stamp):
    names = os.listdir(backup)
    if "closed" in names or "ready" not in names:
        return []
    for name in names:
        if name.startswith("undo-"):
            device, inode = read(backup, name)[1]
            if name.startswith(f"undo-{device}-{inode}-"):
                return []
    ready = parse(read(backup, "ready", private=True)[0])[1]
    raw = read(backup, "plan", private=True)[0]
    if hashlib.sha256(raw).hexdigest() != ready["plan"]:
        raise ValueError
    plan = parse(raw)[1]
    if plan["target"] != str(home):
        return []
    filename = plan["backup"]
    if filename not in (backup_name(plan["before"]), backup_name(plan["before"], "-" + stamp)):
        raise ValueError
    before = read(account, filename, private=True)[0]
    rules = plan["rules"]
    if not isinstance(rules, list) or not rules or not all(isinstance(rule, str) and rule.startswith("Bash(")
                                                          and rule.isprintable() for rule in rules):
        raise ValueError
    if plan["before"] is None:
        if before or "replacement" in names:
            return []
    else:
        if "replacement" not in names:
            return []
        displaced = read(backup, "replacement")
        if list(displaced[1]) != plan["before"] or displaced[0] != before:
            return []
    settings = parse(before)[1] if before else {}
    if set(asks(settings)).intersection(rules):
        raise ValueError
    print(f"Private backup: ~/{filename}")
    return rules, settings


def undo(home, label, confirm, status):
    with directory(None, home) as folder, recovery_folder(home) as account:
        check_folder(home, folder)
        original = snapshot(folder)
        current = asks(parse(original[0])[1]) if original else []
        for name in sorted(os.listdir(account), reverse=True):
            if not name.startswith(PREFIX) or not name[len(PREFIX):].isdecimal():
                continue
            with directory(account, name, private=True) as backup:
                record = pending(account, home, backup, name[len(PREFIX):])
                if not record:
                    continue
                rules, before = record
                remove = []
                for rule in rules:
                    if current.count(rule) != 1:
                        reason = "ambiguous" if rule in current else "missing"
                        print(f"Left alone ({reason}): {json.dumps(rule)}")
                    else:
                        remove.append(rule)
                if not remove:
                    create(backup, "closed", b"")
                    return 0
                print(f"Remove {json.dumps(remove)} from permissions.ask in {label}/{TARGET}?")
                if confirm() != "yes\n":
                    return 0
                updated = edit(original[0], remove, before=before)
                install(home, folder, backup, original, updated, status)
                print(f"Removed from {label}/{TARGET}.")
                return 0
    print("No identifiable changes to undo.")
    return 0
