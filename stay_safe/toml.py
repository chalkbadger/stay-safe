import sys

if sys.version_info >= (3, 11):
    from tomllib import TOMLDecodeError, loads
else:
    from ._tomli import TOMLDecodeError, loads
