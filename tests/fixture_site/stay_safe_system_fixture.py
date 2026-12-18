import errno
import os
import sys


def no_system_policy(event, arguments):
    if event == "open" and arguments[0] == "/":
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
        if arguments[2] & flags == flags:
            raise FileNotFoundError(errno.ENOENT, "No system settings folder in this fixture")


sys.addaudithook(no_system_policy)
