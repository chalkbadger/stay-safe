import errno
import os


def directory_open_without_host_policy(open_file):
    def open_fixture(path, flags, *args, **kwargs):
        if path == "/" and flags == os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY:
            raise FileNotFoundError(errno.ENOENT, "No system settings folder in this fixture")
        return open_file(path, flags, *args, **kwargs)

    return open_fixture


os.open = directory_open_without_host_policy(os.open)
