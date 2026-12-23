import ctypes
import os
import sys


def parent(pid):
    system = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
    short_info = ctypes.create_string_buffer(64)
    if system.proc_pidinfo(pid, 13, ctypes.c_uint64(0), short_info, len(short_info)) != len(short_info):
        raise ValueError
    if int.from_bytes(short_info.raw[:4], sys.byteorder) != pid:
        raise ValueError
    return int.from_bytes(short_info.raw[4:8], sys.byteorder)


def arguments(pid):
    system = ctypes.CDLL("/usr/lib/libSystem.B.dylib")
    mib = (ctypes.c_int * 3)(1, 49, pid)
    argc_size = ctypes.sizeof(ctypes.c_int)
    buffer = ctypes.create_string_buffer(os.sysconf("SC_ARG_MAX") + argc_size)
    size = ctypes.c_size_t(len(buffer))
    if system.sysctl(mib, len(mib), buffer, ctypes.byref(size), None, 0) != 0 or size.value > len(buffer):
        raise ValueError
    data = buffer.raw[:size.value]
    argc = int.from_bytes(data[:argc_size], sys.byteorder, signed=True)
    if argc <= 0:
        raise ValueError
    start = data.index(b"\0", argc_size) + 1
    words = data[start:].lstrip(b"\0").split(b"\0", argc)
    if len(words) != argc + 1:
        raise ValueError
    return words[:argc]
