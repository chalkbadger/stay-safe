import os
import stat

from .codex import open_input


def metadata(path, limit, single_link=False):
    if single_link and path.lstat().st_nlink != 1:
        raise ValueError
    with os.fdopen(open_input(path), "rb") as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit or (single_link and info.st_nlink != 1):
            raise ValueError
        data = stream.read(limit + 1)
        if len(data) > limit:
            raise ValueError
        return data
