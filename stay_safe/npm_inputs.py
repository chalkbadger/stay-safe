import json
import os
import re
import stat

from .claude import close_folder, folder_entry_metadata, open_folder


NPM_DIRECTORY = "node_modules"
NPM_LIFECYCLE = {"preinstall", "install", "postinstall"}
NPM_NAME = re.compile(r"[A-Za-z0-9_~!()'*-][A-Za-z0-9_.~!()'*-]*")
NPM_DIRECTORY_LIMIT = 2048
NPM_FILE_LIMIT = 1024
NPM_BYTE_LIMIT = 8 * 1024 * 1024
JSON_SPACE = re.compile(r"[ \t\r\n]*")
JSON_DECODER = json.JSONDecoder()
MISSING = "This package is missing package.json."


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
        if remaining < limit and self.bytes == 0 and os.fstat(stream.fileno()).st_size != remaining:
            raise NpmInputLimit("The installed npm lifecycle byte limit was reached. Remaining inputs were skipped.")
        return content


def directory_manifests(name, label, parent=None):
    folder = open_folder(name, parent)
    try:
        if os.name == "nt":
            from .windows_readers import checked_directory

            with checked_directory(folder) as checked:
                yield from npm_manifests(checked, label)
        else:
            yield from npm_manifests(folder, label)
    finally:
        close_folder(folder)


def npm_entries(folder):
    names = os.listdir(folder)
    if len(names) > NPM_DIRECTORY_LIMIT:
        raise NpmInputLimit("The installed npm lifecycle directory entry limit was reached. This folder was skipped.")
    result = []
    for name in names:
        if not NPM_NAME.fullmatch(name.removeprefix("@")):
            continue
        info = folder_entry_metadata(name, folder)
        reparse = os.name == "nt" and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
        if stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode) or reparse:
            result.append(name)
    return sorted(result)


def manifest_absent(package):
    try:
        folder_entry_metadata("package.json", package)
    except FileNotFoundError:
        return True
    return False


def missing_manifest(folder, name):
    try:
        if os.name == "nt":
            from .windows_readers import checked_directory

            with checked_directory(folder / name) as package:
                return manifest_absent(package)
        package = open_folder(name, folder)
        try:
            return manifest_absent(package)
        finally:
            close_folder(package)
    except OSError:
        return False


def npm_manifests(folder, path):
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
                yield from directory_manifests(name, scope, folder)
            except OSError:
                yield scope, "The npm scope should be a readable directory without links."
        else:
            yield f"{path}/{name}/package.json", MISSING if missing_manifest(folder, name) else None


def installed_manifests(root):
    path = root / NPM_DIRECTORY
    try:
        path.lstat()
        missing = 0
        for name, reason in directory_manifests(path, NPM_DIRECTORY):
            if reason == MISSING:
                missing += 1
                if missing == 2:
                    yield NPM_DIRECTORY, "Other installed packages are missing package.json."
                if missing > 1:
                    continue
            yield name, reason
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
