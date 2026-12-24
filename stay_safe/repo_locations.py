import hashlib


def index_entries(index, wanted, fold=False, sparse=False):
    version = int.from_bytes(index[4:8], "big")
    if index[:4] != b"DIRC" or version not in (2, 3, 4):
        raise ValueError
    for digest in (hashlib.sha1, hashlib.sha256):
        width = digest().digest_size
        if digest(memoryview(index)[:-width]).digest() == index[-width:]:
            break
    else:
        raise ValueError
    end = len(index) - width
    pos, previous, tracked = 12, b"", {}
    for _ in range(int.from_bytes(index[8:12], "big")):
        start = pos
        mode = int.from_bytes(index[pos + 24:pos + 28], "big")
        blob_id = index[pos + 40:pos + 40 + width]
        pos += 40 + width
        flags = int.from_bytes(index[pos:pos + 2], "big")
        pos += 2
        extended = 0
        if flags & 0x4000:
            extended = int.from_bytes(index[pos:pos + 2], "big")
            pos += 2
        prefix = b""
        if version == 4:
            remove = index[pos] & 127
            while index[pos] & 128:
                pos += 1
                remove = ((remove + 1) << 7) + (index[pos] & 127)
                if remove > len(previous):
                    raise ValueError
            pos += 1
            if remove > len(previous):
                raise ValueError
            prefix = previous[:len(previous) - remove]
        nul = index.index(0, pos, end)
        if len(prefix) + nul - pos > 4096:
            raise ValueError
        previous = prefix + index[pos:nul]
        pos = nul + 1
        if version < 4:
            pos += (start - pos) % 8
        if (previous.lower() if fold else previous) in wanted:
            tracked[previous] = (mode, flags, extended, blob_id)
    while pos < end:
        extension = index[pos:pos + 4]
        if pos + 8 > end:
            raise ValueError
        size = int.from_bytes(index[pos + 4:pos + 8], "big")
        if not 65 <= extension[0] <= 90 and not (sparse and extension == b"sdir" and size == 0):
            raise ValueError
        pos += 8 + size
    if pos != end:
        raise ValueError
    return tracked
