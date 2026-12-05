"""Reclassify the pinned pilot's recorded reports without changing them or running an agent."""
from collections import Counter
from hashlib import sha1
import json
from pathlib import Path
import sys
import tomllib

REV = "944bb01b36a0618a856c930aecba35eb692eac63"
CLAUDE_MODE = ("permissions.defaultMode is absent; Claude Code's built-in mode depends on how it starts "
               "and its version, so it was not inferred.")
CODEX_ABSENT = {k + " is absent; the reader does not infer its effective value.": k
                for k in ("approval_policy", "sandbox_mode")}
UNKNOWN = "Settings outside reader coverage were not evaluated: other fields whose names were withheld."


def disposition(harness, message, settings, include_attribution=False):
    if not isinstance(settings, dict):
        return "unresolved"
    if harness == "Claude Code":
        perms = settings.get("permissions", {})
        if message == CLAUDE_MODE and isinstance(perms, dict) and "defaultMode" not in perms:
            return "not set here"
        # Narrow fence for this historical replay. The real reader should classify each field by identity.
        if (include_attribution and message == UNKNOWN and "attribution" in settings and
                set(settings) <= {"$schema", "hooks", "attribution"}):
            a = settings["attribution"]
            if (isinstance(a, dict) and a and set(a) <= {"commit", "pr", "sessionUrl"} and
                    all(type(v) is (bool if k == "sessionUrl" else str) for k, v in a.items())):
                return "link preference understood" if "sessionUrl" in a else "credit text understood"
    elif harness == "Codex" and message in CODEX_ABSENT and CODEX_ABSENT[message] not in settings:
        return "not set here"
    return "unresolved"


def self_check():
    assert disposition("Claude Code", CLAUDE_MODE, {}) == "not set here"
    assert disposition("Claude Code", CLAUDE_MODE, {"permissions": None}) == "unresolved"
    assert disposition("Codex", next(iter(CODEX_ABSENT)), None) == "unresolved"
    assert disposition("Codex", next(iter(CODEX_ABSENT)), {"approval_policy": 7}) == "unresolved"
    assert disposition("Codex", "Selected file missing", {}) == "unresolved"
    assert disposition("Claude Code", UNKNOWN, {"attribution": {"sessionUrl": "false"}}, True) == "unresolved"
    assert disposition("Claude Code", UNKNOWN, {"attribution": {"unknown": True}}, True) == "unresolved"
    assert disposition("Claude Code", UNKNOWN, {"attribution": {"commit": "", "pr": ""}, "unknown": 1}, True) == "unresolved"
    assert disposition("Claude Code", UNKNOWN, {"attribution": {"sessionUrl": False}}, True) == "link preference understood"
    assert "unresolved" in [disposition("Claude Code", m, {}) for m in [CLAUDE_MODE, "Unknown setting"]]


def main(directory):
    totals = Counter()
    manifest = json.loads((directory / "snapshot-manifest.json").read_bytes())
    for repo in manifest:
        for blob in repo["files"]:
            rank, rel = str(repo["rank"]), Path(blob["path"])
            assert rel.as_posix() in {".codex/config.toml", ".claude/settings.json", ".claude/settings.local.json"}
            payload = (directory / "files" / rank / rel).read_bytes()
            assert sha1(b"blob " + str(len(payload)).encode() + b"\0" + payload).hexdigest() == blob["sha"]
            path = directory / "runs" / rank / rel.name
            report = json.loads(path.read_bytes())
            assert report["provenance"]["source_revision"] == REV
            settings = tomllib.loads(payload.decode()) if rel.suffix == ".toml" else json.loads(payload)
            assert isinstance(settings, dict)
            raw = report["inspection_gaps"]
            code = int(path.with_suffix(path.suffix + ".status").read_text())
            assert code == (2 if raw else 0)
            totals["files"] += 1
            totals["actual_incomplete"] += bool(raw)
            for label, include in [("omission_policy", False), ("plus_attribution", True)]:
                classified = [disposition(report["harness"], m.partition(": ")[2], settings, include) for m in raw]
                totals[label + "_incomplete"] += "unresolved" in classified
                totals[label + "_complete"] += "unresolved" not in classified
                if include and raw and "unresolved" not in classified:
                    for item in ("credit text understood", "link preference understood"):
                        totals[item] += item in classified
    print(json.dumps(dict(sorted(totals.items())), indent=2))


if __name__ == "__main__":
    self_check()
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "private-agent-settings-pilot-2026-12-07")
