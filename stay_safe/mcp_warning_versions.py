import re

NUMERIC_RELEASE = r"[0-9]+(?:\.[0-9]+)*"
RELEASE = re.compile(NUMERIC_RELEASE)
AFFECTED = re.compile(rf"(==|<=|<)({NUMERIC_RELEASE})")


def parse_boundary(value, *, affected=False):
    if not isinstance(value, str):
        return None
    return (AFFECTED if affected else RELEASE).fullmatch(value)
