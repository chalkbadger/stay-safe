import errno
import os
import sys


def no_system_policy(event, arguments):
    if event == "open" and arguments[0] == "/":
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
        if arguments[2] & flags == flags:
            raise FileNotFoundError(errno.ENOENT, "No system settings folder in this fixture")


sys.addaudithook(no_system_policy)


if os.environ.get("STAY_SAFE_TEST_BUNDLE"):
    from stay_safe import chalkbadger_data

    chalkbadger_data.FILENAME = os.environ["STAY_SAFE_TEST_BUNDLE"]


if os.environ.get("STAY_SAFE_TEST_SIGNED_CATALOG") == "1":
    from tests.chalkbadger_signature_support import use_fixture_public_key

    use_fixture_public_key()


if os.environ.get("STAY_SAFE_TEST_NO_NETWORK") == "1":
    def no_network(event, arguments):
        if event.startswith("socket."):
            raise AssertionError("A configuration scan tried to access the network")

    sys.addaudithook(no_network)
