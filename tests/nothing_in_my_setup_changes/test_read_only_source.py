import argparse
import ast
import pathlib
import unittest

from tests.support import ROOT

MODULES = {"argparse", "bisect", "dataclasses", "errno", "hashlib", "html", "ipaddress", "json", "os", "pathlib", "posixpath", "re",
           "stat", "sys", "tomllib", "unicodedata", "urllib.parse", "zlib"}
OS_NAMES = {"name", "open", "close", "fdopen", "fstat", "environ", "listdir", "pathsep", "fsencode", "fsdecode", "O_RDONLY", "O_NONBLOCK", "O_NOFOLLOW", "O_DIRECTORY"}
OS_READ_FLAGS = {"O_RDONLY", "O_NONBLOCK", "O_NOFOLLOW", "O_DIRECTORY"}
BANNED_NAMES = {"exec", "eval", "compile", "__import__", "open", "getattr", "importlib",
                "__builtins__", "globals", "vars"}
PATHLIB_ARGPARSE = set(dir(pathlib.Path)) | set(dir(argparse)) | set(dir(argparse.ArgumentParser))
USED_NAMES = {"Path", "match", "relative_to", "absolute", "is_absolute", "anchor", "parts", "home", "resolve", "parents", "parent", "name", "is_dir", "is_file", "stat", "lstat", "read_text", "read_bytes", "as_uri",
              "joinpath", "ArgumentParser", "add_argument", "parse_known_args", "error", "exit"}
WINDOWS_READER = "stay_safe/windows_readers.py"
WINDOWS_MODULE_ATTRIBUTES = {
    "ctypes": {"WinDLL", "WinError", "c_int", "c_void_p", "get_last_error", "sizeof"},
    "kernel": {"CloseHandle", "CreateFileW", "GetFileInformationByHandleEx"},
    "msvcrt": {"open_osfhandle"},
}
WINDOWS_IMPORTS = {"contextlib": {"ExitStack", "contextmanager"}, "ctypes": {"wintypes"}}
WINDOWS_ACCESS = {"FILE_READ_ATTRIBUTES": 0x80, "GENERIC_READ": 0x80000000, "OPEN_EXISTING": 3}
MACOS_PROCESS_READER = "stay_safe/macos_process.py"
MACOS_PROCESS_NAMES = {
    "ctypes": {"CDLL", "byref", "c_int", "c_size_t", "c_uint64", "create_string_buffer", "sizeof"},
    "system": {"proc_pidinfo", "sysctl"},
}
CHALKBADGER_READER = "stay_safe/chalkbadger_data.py"
CHALKBADGER_HTTP_NAMES = {"HTTPSConnection", "HTTPException"}
CLAUDE_READER = "stay_safe/claude.py"
CLAUDE_STARTUP_READER = "stay_safe/claude_startup.py"
CLAUDE_LAUNCHER_READER = "stay_safe/claude_launcher.py"
SCHEDULER_READER = "stay_safe/scheduled_launches.py"
PLIST_IMPORTS = {"plistlib": {"InvalidFileException", "loads"}, "xml.parsers.expat": {"ExpatError"}}
CLAUDE_READER_IMPORTS = {**PLIST_IMPORTS, "grp": {"getgrnam"},
                         "winreg": {"HKEY_CURRENT_USER", "HKEY_LOCAL_MACHINE", "KEY_QUERY_VALUE",
                                    "OpenKey", "QueryValueEx", "REG_EXPAND_SZ", "REG_SZ"}}
CLAUDE_METADATA_NAMES = {"stat", "stat_result", "readlink"}
SETTINGS_WRITER = "stay_safe/fix_files.py"
CREATE_FLAGS = "os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW"
WRITER = "stay_safe/save.py"
WRITER_MODULES = {"tempfile"}
WRITER_OS_NAMES = {"replace", "unlink"}
DESTINATION_STORE = "stay_safe/destination.py"
DESTINATION_DIR_FD = {"mkdir": ("dir_fd",), "replace": ("src_dir_fd", "dst_dir_fd"), "unlink": ("dir_fd",)}
DESTINATION_OS_NAMES = {*DESTINATION_DIR_FD, "fsync", "urandom"}
PACKAGE = "stay_safe"


def own_module(name):
    parts = name.split(".")
    return parts[0] == PACKAGE and len(parts) <= 2


def is_os(node):
    return isinstance(node, ast.Name) and node.id == "os"


def read_only_flags(node, allowed=OS_READ_FLAGS):
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return read_only_flags(node.left, allowed) and read_only_flags(node.right, allowed)
    return isinstance(node, ast.Attribute) and is_os(node.value) and node.attr in allowed


def argument(call, position, keyword):
    if len(call.args) > position:
        return call.args[position]
    return next((k.value for k in call.keywords if k.arg == keyword), None)


def windows_access(node):
    if isinstance(node, ast.IfExp):
        return windows_access(node.body) and windows_access(node.orelse)
    return isinstance(node, ast.Name) and node.id in {"FILE_READ_ATTRIBUTES", "GENERIC_READ"}


def violations(source, filename):
    windows = filename == WINDOWS_READER
    macos_process = filename == MACOS_PROCESS_READER
    writer = filename == WRITER
    scheduler = filename == SCHEDULER_READER
    modules = MODULES | WRITER_MODULES if writer else MODULES
    used_names = USED_NAMES
    if filename == "stay_safe/cli.py":
        used_names = used_names | {"add_mutually_exclusive_group"}
    if filename in ("stay_safe/_tomli/_parser.py", "stay_safe/_tomli/_re.py", "stay_safe/_tomli/_types.py"):
        used_names = used_names | {"__init__", "group"}
        modules = modules | {"__future__", "collections.abc", "datetime", "functools", "types", "typing", "warnings"}
    if filename == CHALKBADGER_READER:
        modules = modules | {"base64"}
    os_names = OS_NAMES | WRITER_OS_NAMES if writer else OS_NAMES
    if filename == CHALKBADGER_READER:
        os_names = os_names | {"O_BINARY"}
    if filename == "stay_safe/fix.py":
        modules = modules | {"termios"}
    if filename == SETTINGS_WRITER:
        modules = modules | {"ctypes", "time", "contextlib"}
        os_names = os_names | {"O_WRONLY", "O_CREAT", "O_EXCL", "getuid", "fsync", "mkdir"}
    if filename == DESTINATION_STORE:
        os_names = os_names | DESTINATION_OS_NAMES
    if filename == CLAUDE_READER:
        os_names = os_names | CLAUDE_METADATA_NAMES
    if windows:
        used_names = used_names | {"drive"}
        os_names = os_names | {"O_BINARY", "path"}
    if filename == CLAUDE_STARTUP_READER:
        os_names = os_names | {"getppid", "getuid"}
    if filename == CLAUDE_LAUNCHER_READER:
        os_names = os_names | {"access", "X_OK"}
        used_names = used_names | {"readlink"}
    if macos_process:
        os_names = os_names | {"sysconf"}
    if scheduler:
        os_names = os_names | {"scandir", "stat"}
    tree = ast.parse(source, filename)
    found = []
    exempt = {id(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)
              and isinstance(n.func, ast.Attribute) and n.func.attr == "replace" and len(n.args) >= 2}

    def report(node, message):
        found.append(f"{filename}:{node.lineno}: {message}")

    cleanup = {id(n.func) for n in ast.walk(tree) if filename == SETTINGS_WRITER and isinstance(n, ast.Call)
               and ast.unparse(n) == "os.unlink('backup.tmp', dir_fd=backup)"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                exempt.add(id(alias))
                if windows and alias.name in {"ctypes", "msvcrt"} and alias.asname is None:
                    continue
                if macos_process and alias.name == "ctypes" and alias.asname is None:
                    continue
                if filename == CHALKBADGER_READER and alias.name == "http.client" and alias.asname is None:
                    continue
                if alias.name not in modules and not own_module(alias.name):
                    report(node, f"import {alias.name} is outside the allowed modules")
                elif alias.name == "os" and alias.asname not in (None, "os"):
                    report(node, "os may not be renamed")
        elif isinstance(node, ast.ImportFrom):
            if windows and node.level == 0 and all(
                    alias.name in WINDOWS_IMPORTS.get(node.module, ()) and alias.asname is None for alias in node.names):
                continue
            plist_imports = PLIST_IMPORTS if scheduler else CLAUDE_READER_IMPORTS if filename == CLAUDE_READER else {}
            if node.level == 0 and all(
                    alias.name in plist_imports.get(node.module, ()) for alias in node.names):
                continue
            if filename == "stay_safe/logins.py" and node.level == 0 and node.module == "datetime" and all(
                    alias.name in {"datetime", "timezone"} and alias.asname is None for alias in node.names):
                continue
            if filename == CHALKBADGER_READER and node.level == 0 and node.module == "datetime" and all(
                    alias.name == "date" and alias.asname is None for alias in node.names):
                continue
            if filename == CLAUDE_STARTUP_READER and node.level == 0 and node.module == "time" and all(
                    alias.name == "time" and alias.asname is None for alias in node.names):
                continue
            if node.level == 0 and node.module not in modules:
                report(node, f"import from {node.module} is outside the allowed modules")
            elif node.level > 1:
                report(node, "import from outside the package")
            elif node.module == "os":
                report(node, "from os import is not allowed; use os.<name>")
        elif filename == CHALKBADGER_READER and isinstance(node, ast.Attribute) and ast.unparse(node.value) == "http.client":
            if node.attr not in CHALKBADGER_HTTP_NAMES:
                report(node, f"http.client.{node.attr} is outside the allowed publish-data client names")
        elif macos_process and isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in MACOS_PROCESS_NAMES:
            if node.attr not in MACOS_PROCESS_NAMES[node.value.id]:
                report(node, f"{node.value.id}.{node.attr} is outside the allowed macOS process reader names")
        elif windows and isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in WINDOWS_MODULE_ATTRIBUTES:
            if node.attr not in WINDOWS_MODULE_ATTRIBUTES[node.value.id]:
                report(node, f"{node.value.id}.{node.attr} is outside the allowed Windows reader names")
        elif windows and isinstance(node, ast.Attribute) and ast.unparse(node.value) == "os.path":
            if node.attr != "abspath":
                report(node, f"os.path.{node.attr} is outside the allowed Windows reader names")
        elif windows and isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in WINDOWS_ACCESS:
                    if not (isinstance(node.value, ast.Constant) and node.value.value == WINDOWS_ACCESS[target.id]):
                        report(node, f"{target.id} must keep its read-only Windows value")
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            report(node, f"{node.id} is not allowed")
        elif isinstance(node, ast.Attribute) and is_os(node.value):
            if id(node) not in cleanup and node.attr not in os_names:
                report(node, f"os.{node.attr} is outside the allowed os names")
        elif isinstance(node, ast.Attribute) and node.attr in {"__builtins__", "importlib"}:
            report(node, f"{node.attr} is not allowed")
        elif isinstance(node, (ast.Attribute, ast.alias)) and id(node) not in exempt:
            name = node.attr if isinstance(node, ast.Attribute) else node.name
            if name in PATHLIB_ARGPARSE and name not in used_names:
                report(node, f"{name} is outside the allowed pathlib and argparse names")
        if filename == SETTINGS_WRITER and isinstance(node, ast.Attribute):
            value = ast.unparse(node.value)
            if value == "ctypes" and node.attr not in ("CDLL", "get_errno"):
                report(node, "only CDLL and errno are needed for atomic exchange")
            if value.startswith("ctypes.CDLL(") and ast.unparse(node) not in {
                    "ctypes.CDLL(None, use_errno=True).renameat2", "ctypes.CDLL('/usr/lib/libSystem.B.dylib', use_errno=True).renameatx_np"}:
                report(node, "only atomic rename calls are allowed")
        if windows and isinstance(node, ast.Call):
            function = ast.unparse(node.func)
            if function == "ctypes.WinDLL":
                library = argument(node, 0, "name")
                if not (isinstance(library, ast.Constant) and library.value == "kernel32"):
                    report(node, "only kernel32 may be loaded")
            elif function in {"create_file", "kernel.CreateFileW"}:
                disposition = argument(node, 4, "dwCreationDisposition")
                if not windows_access(argument(node, 1, "dwDesiredAccess")) or not (
                        isinstance(disposition, ast.Name) and disposition.id == "OPEN_EXISTING"):
                    report(node, "CreateFileW must open an existing path for read access")
            elif function == "msvcrt.open_osfhandle" and not read_only_flags(
                    argument(node, 1, "flags"), {"O_RDONLY", "O_BINARY"}):
                report(node, "open_osfhandle flags must be read-only")
        if macos_process and isinstance(node, ast.Call):
            function = ast.unparse(node.func)
            if function == "ctypes.CDLL" and (len(node.args) != 1 or not isinstance(node.args[0], ast.Constant)
                                               or node.args[0].value != "/usr/lib/libSystem.B.dylib"):
                report(node, "only the system library may be loaded")
            elif function == "system.sysctl" and (len(node.args) != 6 or ast.unparse(node.args[4]) != "None"
                                                  or ast.unparse(node.args[5]) != "0"):
                report(node, "sysctl must use a null write buffer and zero write size")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and is_os(node.func.value):
            read_flags = OS_READ_FLAGS | {"O_BINARY"} if filename == CHALKBADGER_READER else OS_READ_FLAGS
            if filename == SETTINGS_WRITER and node.func.attr == "open" and len(node.args) == 3 and (
                    ast.unparse(node.args[1]) == CREATE_FLAGS and ast.unparse(node.args[2]) == "384"
                    and isinstance(argument(node, 3, "dir_fd"), ast.Name)):
                continue
            if filename == SETTINGS_WRITER and node.func.attr == "fdopen" and len(node.args) == 2 and (
                    isinstance(node.args[1], ast.Constant) and node.args[1].value == "wb"):
                continue
            if filename == DESTINATION_STORE and node.func.attr in DESTINATION_DIR_FD:
                if not all(isinstance(argument(node, 99, name), ast.Name) for name in DESTINATION_DIR_FD[node.func.attr]):
                    report(node, f"os.{node.func.attr} requires a store folder descriptor")
            if node.func.attr == "open" and not read_only_flags(argument(node, 1, "flags"), read_flags):
                report(node, "os.open flags must be read-only")
            elif node.func.attr == "fdopen" and not writer:
                mode = argument(node, 1, "mode")
                if mode is not None and not (isinstance(mode, ast.Constant) and mode.value in {"r", "rb"}):
                    report(node, "os.fdopen mode must be read-only")
            elif scheduler and node.func.attr == "scandir":
                if not isinstance(argument(node, 0, "path"), ast.Name):
                    report(node, "os.scandir requires a directory descriptor")
            elif (filename == CLAUDE_READER or scheduler) and node.func.attr in {"stat", "readlink"}:
                if not isinstance(argument(node, 1, "dir_fd"), ast.Name):
                    report(node, f"os.{node.func.attr} requires a directory descriptor")
                if node.func.attr == "stat":
                    follow = argument(node, 2, "follow_symlinks")
                    if not (isinstance(follow, ast.Constant) and follow.value is False):
                        report(node, "os.stat must leave symbolic links unfollowed")
    return sorted(found, key=lambda line: (int(line.split(":")[1]), line))


class ReadOnlySourceTests(unittest.TestCase):
    def test_package_source_uses_only_allowed_imports_calls_and_os_names(self):
        sources = sorted((ROOT / "stay_safe").rglob("*.py"))
        self.assertIn(ROOT / "stay_safe" / "codex.py", sources)
        found = [line for path in sources
                 for line in violations(path.read_text(encoding="utf-8"), path.relative_to(ROOT).as_posix())]
        self.assertEqual(found, [])

    # Why: #1839
    def test_only_the_settings_writer_can_create_exclusive_private_files(self):
        create = f"os.open(name, {CREATE_FLAGS}, 0o600, dir_fd=fd)"
        self.assertEqual(violations(create, SETTINGS_WRITER), [])
        for path in ("stay_safe/cli.py", WRITER, "stay_safe/fix.py"):
            self.assertTrue(violations(create, path))
        for bad in (create.replace("0o600", "0o644"), create.replace(" | os.O_EXCL", ""),
                    "os.replace(a, b)", "os.unlink(a)", "os.unlink('settings.json', dir_fd=backup)", "ctypes.CDLL(None).system(cmd)", "import subprocess"):
            self.assertTrue(violations(bad, SETTINGS_WRITER))

    def test_each_planted_violation_is_reported_with_file_and_line(self):
        cases = {
            "import subprocess": ["import subprocess is outside the allowed modules"],
            "from urllib import request": ["import from urllib is outside the allowed modules"],
            "import os as o": ["os may not be renamed"],
            "from os import system": ["from os import is not allowed; use os.<name>"],
            "exec(text)": ["exec is not allowed"],
            "eval(text)": ["eval is not allowed"],
            "compile(text, 'x', 'exec')": ["compile is not allowed"],
            "__import__('socket')": ["__import__ is not allowed"],
            "open(p, 'w')": ["open is not allowed"],
            "with open(p) as f: pass": ["open is not allowed"],
            "os.posix_spawn(p, [], {})": ["os.posix_spawn is outside the allowed os names"],
            "os.system('git')": ["os.system is outside the allowed os names"],
            "os.stat(p, dir_fd=d, follow_symlinks=False)": ["os.stat is outside the allowed os names"],
            "os.readlink(p, dir_fd=d)": ["os.readlink is outside the allowed os names"],
            "from grp import getgrnam": ["import from grp is outside the allowed modules"],
            "os.open(p, 1)": ["os.open flags must be read-only"],
            "os.open(p, os.O_RDONLY | os.O_CREAT)": ["os.O_CREAT is outside the allowed os names",
                                                    "os.open flags must be read-only"],
            "os.fdopen(fd, 'w')": ["os.fdopen mode must be read-only"],
            "os.fdopen(fd, mode=m)": ["os.fdopen mode must be read-only"],
            "Path(p).write_text('x')": ["write_text is outside the allowed pathlib and argparse names"],
            "Path(p).open('w')": ["open is outside the allowed pathlib and argparse names"],
            "Path(p).unlink()": ["unlink is outside the allowed pathlib and argparse names"],
            "Path(p).replace(q)": ["replace is outside the allowed pathlib and argparse names"],
            "getattr(os, name)": ["getattr is not allowed"],
            "lookup = getattr": ["getattr is not allowed"],
            "import importlib": ["import importlib is outside the allowed modules"],
            "__builtins__['eval'](text)": ["__builtins__ is not allowed"],
            "globals()['x']": ["globals is not allowed"],
            "vars(os)['system']": ["vars is not allowed"],
            "import tempfile": ["import tempfile is outside the allowed modules"],
            "os.replace(p, q)": ["os.replace is outside the allowed os names"],
            "os.unlink(p)": ["os.unlink is outside the allowed os names"],
        }
        for source, messages in cases.items():
            with self.subTest(source=source):
                self.assertEqual(violations("\n" + source + "\n", "stay_safe/planted.py"),
                                 [f"stay_safe/planted.py:2: {m}" for m in messages])
        claude_cases = {
            "os.readlink(p)": ["os.readlink requires a directory descriptor"],
            "os.stat(p, dir_fd=d)": ["os.stat must leave symbolic links unfollowed"],
            "os.stat(p, dir_fd=None, follow_symlinks=False)": ["os.stat requires a directory descriptor"],
            "from grp import getgrgid": ["import from grp is outside the allowed modules"],
        }
        for source, messages in claude_cases.items():
            with self.subTest(source=source):
                self.assertEqual(violations(source, CLAUDE_READER), [f"{CLAUDE_READER}:1: {m}" for m in messages])

    # Why: #1104
    def test_only_the_chalkbadger_reader_may_use_the_https_client(self):
        source = "import http.client\nhttp.client.HTTPSConnection(host)"
        self.assertEqual(violations(source, CHALKBADGER_READER), [])
        self.assertEqual(violations(source, "stay_safe/planted.py"),
                         ["stay_safe/planted.py:1: import http.client is outside the allowed modules"])
        for source in ("import http.client as http", "import socket", "http.client.HTTPConnection(host)",
                       "path.open('wb')", "os.open(path, os.O_RDWR)"):
            with self.subTest(source=source):
                self.assertTrue(violations(source, CHALKBADGER_READER))

    # Why: #989
    def test_windows_native_calls_accept_read_access_only(self):
        cases = {
            'ctypes.WinDLL("shell32")': "only kernel32 may be loaded",
            "kernel.DeleteFileW(path)": "kernel.DeleteFileW is outside the allowed Windows reader names",
            "create_file(p, 0x40000000, share, None, OPEN_EXISTING, flags, None)":
                "CreateFileW must open an existing path for read access",
            "create_file(p, GENERIC_READ, share, None, 2, flags, None)":
                "CreateFileW must open an existing path for read access",
            "GENERIC_READ = 0x40000000": "GENERIC_READ must keep its read-only Windows value",
            "msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_RDWR)":
                "open_osfhandle flags must be read-only",
        }
        for source, message in cases.items():
            with self.subTest(source=source):
                self.assertIn(f"{WINDOWS_READER}:1: {message}", violations(source, WINDOWS_READER))
        for source in ("import ctypes", "import msvcrt"):
            self.assertTrue(violations(source, "stay_safe/planted.py"))

    # Why: #1173
    def test_macos_process_reader_allows_only_the_system_library_and_read_calls(self):
        self.assertEqual(violations('ctypes.CDLL("/usr/lib/libSystem.B.dylib")', MACOS_PROCESS_READER), [])
        self.assertEqual(violations("system.sysctl(mib, 3, buffer, size, None, 0)", MACOS_PROCESS_READER), [])
        for source, message in {
            'ctypes.CDLL("./other.dylib")': "only the system library may be loaded",
            "system.sysctl(mib, 3, buffer, size, write_buffer, 1)": "sysctl must use a null write buffer and zero write size",
            "system.kill(pid, 9)": "system.kill is outside the allowed macOS process reader names",
            "import subprocess": "import subprocess is outside the allowed modules",
        }.items():
            with self.subTest(source=source):
                self.assertEqual(violations(source, MACOS_PROCESS_READER), [f"{MACOS_PROCESS_READER}:1: {message}"])

    def test_the_entry_files_may_import_their_own_package_and_nothing_else_new(self):
        for filename in ("stay_safe/__init__.py", "stay_safe/__main__.py"):
            for source in ("import stay_safe", "import stay_safe.cli", "import stay_safe.cli as cli",
                           "from . import cli", "os.environ.get('PATH', '').split(os.pathsep)"):
                with self.subTest(filename=filename, source=source):
                    self.assertEqual(violations("\n" + source + "\n", filename), [])
            cases = {
                "import shutil": ["import shutil is outside the allowed modules"],
                "import runpy": ["import runpy is outside the allowed modules"],
                "import stay_safe_tools": ["import stay_safe_tools is outside the allowed modules"],
                "import subprocess": ["import subprocess is outside the allowed modules"],
            }
            for source, messages in cases.items():
                with self.subTest(filename=filename, source=source):
                    self.assertEqual(violations("\n" + source + "\n", filename),
                                     [f"{filename}:2: {m}" for m in messages])

    # Why: #961
    def test_the_claude_reader_can_import_the_byte_parser_and_parse_errors(self):
        allowed = ("from plistlib import InvalidFileException, loads as load_plist",
                   "from xml.parsers.expat import ExpatError")
        filenames = ("stay_safe/claude.py", "stay_safe/codex.py")
        for filename in filenames:
            for source in allowed:
                with self.subTest(filename=filename, source=source):
                    expected = ([] if filename == "stay_safe/claude.py" else
                                [f"{filename}:1: import from {source.split()[1]} is outside the allowed modules"])
                    self.assertEqual(violations(source, filename), expected)
        for source in ("import plistlib", "from plistlib import load", "from plistlib import dump",
                       "from plistlib import loads, dump", "from xml.parsers.expat import ParserCreate"):
            with self.subTest(source=source):
                self.assertTrue(any("outside the allowed modules" in violation
                                    for violation in violations(source, "stay_safe/claude.py")))

    def test_the_save_step_may_write_but_still_cannot_run_programs_connect_or_evaluate_input(self):
        allowed = ["import tempfile", "tempfile.mkstemp(dir=d)", "os.fdopen(fd, 'w', encoding='utf-8')",
                   "os.replace(p, q)", "os.unlink(p)"]
        for source in allowed:
            with self.subTest(source=source):
                self.assertEqual(violations("\n" + source + "\n", WRITER), [])
        cases = {
            "import subprocess": ["import subprocess is outside the allowed modules"],
            "import socket": ["import socket is outside the allowed modules"],
            "os.system('git')": ["os.system is outside the allowed os names"],
            "os.remove(p)": ["os.remove is outside the allowed os names"],
            "os.rename(p, q)": ["os.rename is outside the allowed os names"],
            "eval(text)": ["eval is not allowed"],
            "open(p, 'w')": ["open is not allowed"],
            "Path(p).write_text('x')": ["write_text is outside the allowed pathlib and argparse names"],
        }
        for source, messages in cases.items():
            with self.subTest(source=source):
                self.assertEqual(violations("\n" + source + "\n", WRITER), [f"{WRITER}:2: {m}" for m in messages])
