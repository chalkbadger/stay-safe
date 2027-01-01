import ipaddress
from urllib.parse import urlsplit


def split_url(url):
    parts = urlsplit(url)
    if "[" in parts.netloc.rpartition("@")[2]:
        ipaddress.IPv6Address(parts.hostname or "")
    return parts
