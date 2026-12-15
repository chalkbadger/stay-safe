import os
import re
import stat

SEPARATE_NAME = re.compile(r"[a-z]+-[0-9a-f]{6}\.md")
NUMBERED_HEADING = re.compile(r"^## (I\d+\. .+)$", re.MULTILINE)


def incident_files(folder):
    try:
        if not stat.S_ISDIR(folder.lstat().st_mode):
            raise OSError("Expected an incident directory")
        names = os.listdir(folder)
    except FileNotFoundError:
        return []
    files = []
    for name in sorted(names):
        if not SEPARATE_NAME.fullmatch(name):
            continue
        path = folder / name
        try:
            data = path.read_bytes() if stat.S_ISREG(path.lstat().st_mode) else None
        except FileNotFoundError:
            continue
        except OSError:
            data = None
        files.append((name, data))
    return files


class Catalog:
    def __init__(self, path):
        try:
            self.numbered = path.read_bytes()
        except OSError:
            self.numbered = None
        try:
            self.separate = incident_files(path.parent / "incidents")
        except OSError:
            self.separate = None

    def files(self):
        files = {"incidents.md": self.numbered}
        if self.separate is None:
            files["incidents"] = None
        else:
            files.update(("incidents/" + name, data) for name, data in self.separate)
        return files

    def targets(self):
        targets = {}
        try:
            text = (self.numbered or b"").decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeError:
            text = ""
        for heading in NUMBERED_HEADING.findall(text):
            anchor = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
            targets[heading.split(".", 1)[0]] = "incidents.md#" + anchor
        for name, data in self.separate or ():
            if data is None:
                continue
            identifier = name.removesuffix(".md")
            try:
                lines = data.decode("utf-8").strip().splitlines()
            except UnicodeError:
                continue
            if lines and lines[0].startswith(f"## {identifier}. "):
                targets[identifier] = "incidents/" + name
        return targets
