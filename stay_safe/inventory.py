from pathlib import Path


EXCLUDED = "Account and credential files are excluded."
UNREADABLE = "Could not read a regular file without following symbolic links."
TOO_LARGE = "The file exceeds the 1 MiB size limit."


class Inventory:
    def __init__(self):
        self.entries = []
        self.paths = set()
        self.counts = {}

    def numbered(self, kind):
        self.counts[kind] = self.counts.get(kind, 0) + 1
        return f"{kind} {self.counts[kind]} (path withheld)"

    def add(self, label, status="read", reason=None):
        entry = {"source": label, "status": status}
        if reason:
            entry["reason"] = reason
        self.entries.append(entry)
        return entry

    def skipped(self, label, reason):
        return self.add(label, "skipped", reason)

    def outcome(self, label, result):
        if isinstance(result, FileNotFoundError):
            self.add(label, "missing")
        elif isinstance(result, Exception):
            self.skipped(label, failure(result))
        else:
            self.add(label)

    def reader(self, read, kind="Project file"):
        def tracked(name, folder, *, source_label=None, **options):
            result = read(name, folder, **options)
            path = Path(folder) / name
            if path not in self.paths:
                self.paths.add(path)
                fixed = ("Makefile", "package.json", ".git/config", ".vscode/tasks.json", "GEMINI.md", ".gemini/settings.json")
                label = name if kind == "Project file" and name in fixed else self.numbered(kind)
                self.outcome(source_label or label, result)
            return result
        return tracked


def failure(error):
    if isinstance(error, UnicodeDecodeError):
        return "Invalid UTF-8."
    if isinstance(error, IsADirectoryError):
        return "The path is a directory."
    if isinstance(error, OSError):
        return UNREADABLE
    return "The input is invalid or exceeds the read limit."


def record(entry, status="read", reason=None):
    if entry is not None:
        entry["status"] = status
        if reason:
            entry["reason"] = reason
