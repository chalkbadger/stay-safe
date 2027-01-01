import ipaddress
import re
from urllib.parse import urlsplit


def split_url(url):
    parts = urlsplit(url)
    hostport = parts.netloc.rpartition("@")[2]
    if "[" in hostport or "]" in hostport:
        literal = re.fullmatch(r"\[([^\[\]]+)\](?::[0-9]*)?", hostport)
        if not literal:
            raise ValueError
        ipaddress.IPv6Address(literal.group(1))
    return parts
