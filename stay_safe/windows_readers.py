import ctypes
from contextlib import ExitStack, contextmanager
from ctypes import wintypes
import errno
import msvcrt
import os
from pathlib import Path
import stat
import sys

GENERIC_READ = 0x80000000
FILE_READ_ATTRIBUTES = 0x80
FILE_SHARE_READ = 1
FILE_SHARE_WRITE = 2
OPEN_EXISTING = 3
FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
FILE_ATTRIBUTE_TAG_INFO = 9
INVALID_HANDLE = ctypes.c_void_p(-1).value
EXTENDED_PATH = "\\\\?\\"
UNC_PATH = "\\\\"

kernel = ctypes.WinDLL("kernel32", use_last_error=True)
create_file = kernel.CreateFileW
create_file.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
create_file.restype = wintypes.HANDLE
file_information = kernel.GetFileInformationByHandleEx
file_information.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
file_information.restype = wintypes.BOOL
final_path_name = kernel.GetFinalPathNameByHandleW
final_path_name.argtypes = (wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD)
final_path_name.restype = wintypes.DWORD
long_path_name = kernel.GetLongPathNameW
long_path_name.argtypes = (wintypes.LPCWSTR, wintypes.LPWSTR, wintypes.DWORD)
long_path_name.restype = wintypes.DWORD
close_handle = kernel.CloseHandle
close_handle.argtypes = (wintypes.HANDLE,)
close_handle.restype = wintypes.BOOL


def absolute_path(path):
    name = os.path.abspath(path)
    if name.startswith(EXTENDED_PATH + "UNC\\"):
        name = UNC_PATH + name[len(EXTENDED_PATH + "UNC\\"):]
    elif name.startswith(EXTENDED_PATH):
        name = name[len(EXTENDED_PATH):]
    path = Path(name)
    drive = path.drive
    local = len(drive) == 2 and drive[0].isascii() and drive[0].isalpha() and drive[1] == ":"
    unc = drive.startswith(UNC_PATH) and not drive.startswith(UNC_PATH + ".\\")
    if not path.is_absolute() or not (local or unc) or any(":" in part for part in path.parts[1:]):
        raise OSError(errno.EINVAL, "Expected a file or directory path", name)
    return path


def extended_name(path):
    name = str(path)
    if name.startswith(UNC_PATH):
        return EXTENDED_PATH + "UNC\\" + name[len(UNC_PATH):]
    return EXTENDED_PATH + name


def queried_name(query, item, *flags):
    size = query(item, None, 0, *flags)
    if not size:
        raise ctypes.WinError(ctypes.get_last_error())
    buffer = ctypes.create_unicode_buffer(size)
    written = query(item, buffer, size, *flags)
    if not written:
        raise ctypes.WinError(ctypes.get_last_error())
    if written >= size:
        raise OSError(errno.EIO, "Could not verify the opened path")
    return buffer.value


def checked_handle(path, *, directory):
    name = extended_name(path)
    handle = create_file(name, FILE_READ_ATTRIBUTES if directory else GENERIC_READ,
                         FILE_SHARE_READ | FILE_SHARE_WRITE, None, OPEN_EXISTING,
                         FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_BACKUP_SEMANTICS, None)
    if handle == INVALID_HANDLE:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        info = (wintypes.DWORD * 2)()
        if not file_information(handle, FILE_ATTRIBUTE_TAG_INFO, info, ctypes.sizeof(info)):
            raise ctypes.WinError(ctypes.get_last_error())
        if info[0] & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise OSError(errno.ELOOP, "The path contains a reparse point", str(path))
        if directory and not (info[0] & stat.FILE_ATTRIBUTE_DIRECTORY):
            raise NotADirectoryError(errno.ENOTDIR, "Expected a directory", str(path))
        if not directory and info[0] & stat.FILE_ATTRIBUTE_DIRECTORY:
            raise IsADirectoryError(errno.EISDIR, "Expected a file", str(path))
        opened = os.path.normcase(queried_name(final_path_name, handle, 0))
        if opened != os.path.normcase(name):
            long_name = queried_name(long_path_name, name)
            if opened != os.path.normcase(long_name):
                raise OSError(errno.EIO, "The opened path could not be verified", str(path))
    except BaseException:
        close_handle(handle)
        raise
    return handle


@contextmanager
def checked_directory(path):
    path = absolute_path(path)
    with ExitStack() as held:
        for directory in (*reversed(path.parents), path):
            held.callback(close_handle, checked_handle(directory, directory=True))
        yield path


def open_input(path):
    path = absolute_path(path)
    with checked_directory(path.parent):
        sys.audit("open", str(path), None, os.O_RDONLY | os.O_BINARY)
        handle = checked_handle(path, directory=False)
        try:
            return msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            close_handle(handle)
            raise
