from contextlib import contextmanager
from itertools import islice
import json
import os
import re
import stat


NPM_DIRECTORY = "node_modules"
NPM_LIFECYCLE = {"preinstall", "install", "postinstall"}
NPM_NAME = re.compile(r"[A-Za-z0-9_~!()'*-][A-Za-z0-9_.~!()'*-]*")
NPM_DIRECTORY_LIMIT = 512
NPM_FILE_LIMIT = 128
NPM_BYTE_LIMIT = 8 * 1024 * 1024
JSON_SPACE = re.compile(r"[ \t\r\n]*")
JSON_DECODER = json.JSONDecoder()


class NpmInputLimit(ValueError):
    pass


class NpmReadBudget:
    def __init__(self):
        self.files = NPM_FILE_LIMIT
        self.bytes = NPM_BYTE_LIMIT

    def read(self, reader, name, root):
        if self.files == 0:
            return NpmInputLimit("The installed npm lifecycle file limit was reached. Remaining inputs were skipped.")
        if self.bytes == 0:
            return NpmInputLimit("The installed npm lifecycle byte limit was reached. Remaining inputs were skipped.")
        self.files -= 1
        return reader(name, root, read_bytes=self.read_bytes)

    def read_bytes(self, stream, limit):
        remaining = self.bytes
        content = stream.read(min(remaining, limit))
        self.bytes -= len(content)
        if remaining < limit and self.bytes == 0:
            raise NpmInputLimit("The installed npm lifecycle byte limit was reached. Remaining inputs were skipped.")
        return content


@contextmanager
def npm_directory(path, parent=None):
    if os.name == "nt":
        from .windows_readers import checked_directory

        with checked_directory(path if parent is None else parent / path) as checked:
            yield checked
    else:
        folder = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        try:
            yield folder
        finally:
            os.close(folder)


def npm_entries(folder):
    with os.scandir(folder) as entries:
        candidates = list(islice(entries, NPM_DIRECTORY_LIMIT + 1))
        if len(candidates) > NPM_DIRECTORY_LIMIT:
            raise NpmInputLimit("The installed npm lifecycle directory entry limit was reached. This folder was skipped.")
        result = []
        for entry in candidates:
            if not NPM_NAME.fullmatch(entry.name.removeprefix("@")):
                continue
            info = entry.stat(follow_symlinks=False)
            if (stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode)
                    or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                result.append(entry.name)
    return sorted(result)


def npm_manifests(folder, path=NPM_DIRECTORY):
    try:
        names = npm_entries(folder)
    except NpmInputLimit as error:
        yield path, str(error)
        return
    except OSError:
        yield path, "The installed npm packages in this folder could not be listed."
        return
    for name in names:
        if name.startswith("@"):
            if path != NPM_DIRECTORY:
                continue
            scope = f"{path}/{name}"
            try:
                with npm_directory(name, folder) as child:
                    yield from npm_manifests(child, scope)
            except OSError:
                yield scope, "The npm scope should be a readable directory without links."
        else:
            yield f"{path}/{name}/package.json", None


def installed_manifests(root):
    try:
        with npm_directory(root / NPM_DIRECTORY) as folder:
            yield from npm_manifests(folder)
    except FileNotFoundError:
        return
    except OSError:
        yield NPM_DIRECTORY, "The installed npm package folder should be a readable directory without links."


def json_members(text, start):
    index = JSON_SPACE.match(text, start + 1).end()
    while text[index] != "}":
        key, end = JSON_DECODER.raw_decode(text, index)
        colon = JSON_SPACE.match(text, end).end()
        value_start = JSON_SPACE.match(text, colon + 1).end()
        _, end = JSON_DECODER.raw_decode(text, value_start)
        yield key, index, value_start
        index = JSON_SPACE.match(text, end).end()
        if text[index] == "}":
            break
        index = JSON_SPACE.match(text, index + 1).end()


def npm_lifecycle(text):
    package = json.loads(text)
    if not isinstance(package, dict) or not isinstance(package.get("scripts", {}), dict):
        raise ValueError("invalid npm scripts")
    if not package.get("scripts"):
        return ()
    start = JSON_SPACE.match(text).end()
    for key, _, value_start in json_members(text, start):
        if key == "scripts":
            scripts_start = value_start
    offsets = {key: position for key, position, _ in json_members(text, scripts_start)
               if key in NPM_LIFECYCLE}
    return [(text.count("\n", 0, position) + 1, key, package["scripts"][key])
            for key, position in sorted(offsets.items(), key=lambda item: item[1])]
