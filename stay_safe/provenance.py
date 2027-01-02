import hashlib
import json
import os
from pathlib import Path
import re

from .incidents import Catalog

ROOT = Path(__file__).resolve().parents[1]
INSTALLED = (ROOT / "stay_safe/package.txt").is_file()
REPOSITORY = "https://github.com/chalkbadger/stay-safe"
MCP_READ_ONLY_CATALOG = "stay_safe/mcp_read_only.json"
SOURCE_FILES = (
    "stay_safe/__init__.py", "stay_safe/__main__.py", "stay_safe/activity.py", "stay_safe/approval_decision.py",
    "stay_safe/claims/__init__.py", "stay_safe/claims/saved_approvals.py", "stay_safe/claims/secrets.py", "stay_safe/claims/skills.py",
    "stay_safe/claude.py",
    "stay_safe/claude_asks.py", "stay_safe/claude_decisions.py", "stay_safe/claude_env.py",
    "stay_safe/claude_instruction_state.py", "stay_safe/claude_report.py",
    "stay_safe/claude_report_connections.py", "stay_safe/claude_report_context.py",
    "stay_safe/claude_report_finding_text.py", "stay_safe/claude_report_findings.py",
    "stay_safe/claude_report_hooks.py", "stay_safe/claude_report_opening.py",
    "stay_safe/claude_report_permissions.py", "stay_safe/claude_report_sandbox.py",
    "stay_safe/claude_report_configuration.py", "stay_safe/claude_web.py",
    "stay_safe/claude_launcher.py", "stay_safe/claude_skills.py", "stay_safe/claude_startup.py", "stay_safe/macos_process.py",
    "stay_safe/cli.py", "stay_safe/codex.py", "stay_safe/destination.py", "stay_safe/disclosure.py", "stay_safe/message_text.py",
    "stay_safe/selected_file.py", "stay_safe/other_projects.py",
    "stay_safe/codex_instructions.py", "stay_safe/codex_permissions.py",
    "stay_safe/codex_rules.py", "stay_safe/incidents.py", "stay_safe/instructions.py", "stay_safe/npm_inputs.py",
    "stay_safe/project_launches.py", "stay_safe/model_shell.py",
    "stay_safe/project_launch_sources.py", "stay_safe/provenance.py", "stay_safe/report.py", "stay_safe/rules.py",
    "stay_safe/launcher_guard.py", "stay_safe/logins.py",
    "stay_safe/fix.py", "stay_safe/fix_files.py", "stay_safe/fix_json.py",
    "stay_safe/expected_repo.py", "stay_safe/git_objects.py", "stay_safe/repo_locations.py", "stay_safe/save.py",
    "stay_safe/toml.py", "stay_safe/urls.py",
    "stay_safe/scheduled_launches.py", "stay_safe/startup_summary.py", "stay_safe/short_report.py",
    "stay_safe/windows_readers.py", "stay_safe/chalkbadger_data.py",
    "stay_safe/financial_services.py", "stay_safe/mcp_advisories.py", "stay_safe/mcp_read_only.py",
    "stay_safe/mcp_read_only_warnings.py", "stay_safe/mcp_warning_versions.py",
    MCP_READ_ONLY_CATALOG, "stay_safe/stay-safe-v1.json",
    "stay_safe/_tomli/__init__.py", "stay_safe/_tomli/_parser.py", "stay_safe/_tomli/_re.py", "stay_safe/_tomli/_types.py",
    "harnesses/codex.md", "harnesses/claude-code.md",
)
RELEASE_FILE = "stay_safe/release.txt"
GAP = "Revision unknown; checkout source links are withheld."
COMMIT = re.compile(r"(?!0{40})[0-9a-f]{40}")


def valid_ref(ref):
    return (ref.startswith("refs/") and not ref.endswith(".") and ".." not in ref and "@{" not in ref
            and not any(ord(c) < 0x20 or ord(c) == 0x7f or c in " ~^:?*[\\" for c in ref)
            and not any(part == "" or part.startswith(".") or part.endswith(".lock") for part in ref.split("/")))


def checkout_revision(root=ROOT):
    try:
        gitdir = root / ".git"
        if gitdir.is_file():
            pointer = gitdir.read_text(encoding="utf-8").strip()
            if not pointer.startswith("gitdir: "):
                return None
            gitdir = root / pointer[8:]
        head = (gitdir / "HEAD").read_text(encoding="utf-8").removesuffix("\n")
        if COMMIT.fullmatch(head):
            return head
        ref = head[5:]
        if not head.startswith("ref: ") or not valid_ref(ref):
            return None
        common = gitdir
        if (gitdir / "commondir").is_file():
            common = gitdir / (gitdir / "commondir").read_text(encoding="utf-8").strip()
        loose = common / ref
        if loose.is_file():
            value = loose.read_text(encoding="utf-8").strip()
            return value if COMMIT.fullmatch(value) else None
        for line in (common / "packed-refs").read_text(encoding="utf-8").splitlines():
            fields = line.split()
            if len(fields) == 2 and fields[1] == ref and COMMIT.fullmatch(fields[0]):
                return fields[0]
    except (OSError, ValueError):
        pass
    return None


def archive_revision(root=ROOT):
    try:
        value = (root / RELEASE_FILE).read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return None
    return value if COMMIT.fullmatch(value) else None


def source_revision(root=ROOT):
    if (root / "stay_safe/package.txt").is_file():
        try:
            value = (root / "stay_safe/package.txt").read_text(encoding="utf-8").strip()
        except (OSError, ValueError):
            return None, None
        return (value if COMMIT.fullmatch(value) else None), "installed package commit"
    try:
        names = os.listdir(root)
    except OSError:
        return None, None
    if ".git" in names:
        return checkout_revision(root), "checkout commit"
    return archive_revision(root), "release archive commit"


def resource(name, root=ROOT):
    if (root / "stay_safe/package.txt").is_file() and not name.startswith("stay_safe/"):
        return root / "stay_safe/data" / name
    return root / name


def read_catalog(root=ROOT):
    return Catalog(resource("incidents.md", root))


def source_bytes(name, root=ROOT):
    try:
        return resource(name, root).read_bytes()
    except OSError:
        return None


def fingerprints(root=ROOT, catalog=None, *, snapshots=None):
    files = (read_catalog(root) if catalog is None else catalog).files()
    hashes = {}
    snapshots = snapshots or {}
    for name in SOURCE_FILES:
        data = snapshots[name] if name in snapshots else source_bytes(name, root)
        hashes[name] = hashlib.sha256(data).hexdigest() if data is not None else None
    for name, data in files.items():
        hashes[name] = hashlib.sha256(data).hexdigest() if data is not None else None
    return hashes


def identify(root=ROOT, hashes=None):
    hashes = fingerprints(root) if hashes is None else hashes
    digest = hashlib.sha256(json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    revision, status = source_revision(root)
    return {"tool_revision": "sha256:" + digest,
              "rules_revision": "sha256:" + hashes["stay_safe/rules.py"] if hashes["stay_safe/rules.py"] else None,
              "source_revision": revision, "source_status": status if revision else "revision unknown",
              "local_modifications": "not checked"}


def source_link(revision, path):
    if not isinstance(revision, str) or not COMMIT.fullmatch(revision):
        return None
    return f"{REPOSITORY}/blob/{revision}/{path}"


EXCLUDED = "Account and credential files are excluded."
UNREADABLE = "Could not read a regular file without following symbolic links."
TOO_LARGE = "The file exceeds the 1 MiB size limit."


class Inventory:
    def __init__(self):
        self.outcomes = []
        self.paths = set()
        self.counts = {}

    @property
    def entries(self):
        return [item for item in self.outcomes if item["status"] != "missing"]

    def numbered(self, kind):
        self.counts[kind] = self.counts.get(kind, 0) + 1
        return f"{kind} {self.counts[kind]} (path withheld)"

    def add(self, label, status="read", reason=None):
        entry = {"source": label, "status": status}
        if reason:
            entry["reason"] = reason
        self.outcomes.append(entry)
        return entry

    def skipped(self, label, reason):
        return self.add(label, "skipped", reason)

    def outcome(self, label, result):
        if isinstance(result, FileNotFoundError):
            return
        if isinstance(result, Exception):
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
