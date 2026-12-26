from .codex import bounded_descriptor, open_input


def metadata(path, limit, single_link=False):
    if single_link and path.lstat().st_nlink != 1:
        raise ValueError
    data, _, reason = bounded_descriptor(open_input(path), limit, single_link=single_link, check_size=True)
    if reason:
        raise ValueError
    return data
