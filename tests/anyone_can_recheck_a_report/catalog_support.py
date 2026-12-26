import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from tests.anyone_can_recheck_a_report.git_support import GitCase
from tests.independent_incidents.test_incidents import FIRST, SECOND, entry
from tests.support import hang_guard

CITATION_GAP = "Committed incident citations are incomplete; source links are unavailable."
NUMBERED = "incidents.md#i2-home-directory-added-to-a-delete-command"
AGENTS = {
    "codex": ("config.toml", 'approval_policy = "never"\nsandbox_mode = "read-only"\n'),
    "claude": ("settings.json", '{"permissions":{"defaultMode":"bypassPermissions"}}\n'),
}

DRIVER = r'''
from contextlib import suppress
from functools import cache
import json
import os
from pathlib import Path
import stat
import sys

plan = json.loads(sys.stdin.read())
posix = os.name == "posix"
resolve_path = cache(os.path.realpath) if posix else os.path.realpath
watched = {resolve_path(p): p for p in plan["watch"]}
state = {"active": False, "inject": None, "events": [], "points": 0, "injected": False, "last": None}


def apply(change):
    path = Path(change["path"])
    if posix:
        with suppress(FileNotFoundError):
            if not stat.S_ISREG(path.lstat().st_mode):
                raise ValueError(f"Catalog mutation target must be a regular file or absent: {path}")
    if change["data"] is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(bytes.fromhex(change["data"]))


def hook(event, args):
    if not state["active"] or event not in ("open", "os.listdir", "os.scandir"):
        return
    target = args[0] if args else None
    if event == "open" and isinstance(args[2], int) and args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
        return
    if isinstance(target, (str, bytes, os.PathLike)):
        real = resolve_path(os.fsdecode(target))
        opener = event == "open" and args[1] is None and state["last"] == ["open", real, True]
        if real in watched and not opener:
            state["events"].append([event, watched[real]])
        state["last"] = [event, real, event == "open" and args[1] is not None]
    state["points"] += 1
    if state["inject"] is not None and state["points"] == state["inject"]["at"]:
        state["active"] = False
        apply(state["inject"]["change"])
        state["injected"] = True
        state["active"] = True


sys.addaudithook(hook)
if plan["agent"] == "codex":
    from stay_safe.report import inspect
else:
    from stay_safe.claude_report import inspect


def report(inject=None):
    state.update(active=True, inject=inject, events=[], points=0, injected=False, last=None)
    try:
        result = inspect([Path(plan["config"])])
    finally:
        state["active"] = False
    return {"tool_revision": result["provenance"]["tool_revision"],
            "source_revision": result["provenance"]["source_revision"],
            "incident_links": result["incident_links"], "inspection_gaps": result["inspection_gaps"],
            "cited": sorted({i for risk in result["risks"] for i in risk["incidents"]}),
            "events": state["events"], "points": state["points"], "injected": state["injected"]}


report()
results = []
for step in plan["steps"]:
    if step.get("setup"):
        apply(step["setup"])
    results.append(report(step.get("inject")))
print(json.dumps(results))
'''


def change(path, data):
    return {"path": str(path), "data": None if data is None else data.hex()}


def inventory_digest(code, data):
    paths = {}
    for path in sorted((code / "stay_safe").rglob("*.py")):
        paths[path.relative_to(code).as_posix()] = path
    for path in ("stay_safe/mcp_read_only.json", "stay_safe/stay-safe-v1.json"):
        paths[path] = code / path
    for name in ("harnesses/codex.md", "harnesses/claude-code.md", "incidents.md"):
        paths[name] = data / name
    folder = data / "incidents"
    for name in sorted(os.listdir(folder)) if folder.is_dir() else ():
        if name.endswith(".md") and name != "README.md":
            paths["incidents/" + name] = folder / name
    hashes = {}
    for name, path in paths.items():
        try:
            separate = name.startswith("incidents/")
            hashes[name] = None if separate and not path.is_file() or path.is_symlink() else \
                hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            hashes[name] = None
    encoded = json.dumps(hashes, sort_keys=True, separators=(",", ":")).encode()
    return "sha256:" + hashlib.sha256(encoded).hexdigest()


class CatalogCase(GitCase):
    def cited_checkout(self, name="checkout"):
        checkout = self.checkout(name)
        (checkout / "incidents" / f"{FIRST}.md").write_text(entry(FIRST), encoding="utf-8")
        rules = checkout / "stay_safe/rules.py"
        rules.write_text(rules.read_text(encoding="utf-8").replace('"I2",', f'"I2", "{FIRST}",', 1), encoding="utf-8")
        self.git(checkout, "add", "stay_safe/rules.py", f"incidents/{FIRST}.md")
        self.git(checkout, "commit", "-m", "Cite a separate incident alongside the numbered ones")
        return checkout

    def agent_config(self, agent):
        name, text = AGENTS[agent]
        return self.config(text, f"{agent}-{name}")

    def drive(self, agent, data, steps, *, cwd, pythonpath=None):
        catalog = [data / "incidents.md", data / "incidents", data / "incidents" / f"{FIRST}.md",
                   data / "incidents" / f"{SECOND}.md"]
        plan = {"agent": agent, "config": str(self.agent_config(agent)), "watch": [str(p) for p in catalog],
                "steps": steps}
        env = {"HOME": str(self.root / "home"), "PATH": os.environ.get("PATH", "")}
        if pythonpath:
            env["PYTHONPATH"] = str(pythonpath)
        run = subprocess.run([sys.executable, "-B", "-c", DRIVER], input=json.dumps(plan), cwd=cwd, env=env,
                             text=True, capture_output=True, timeout=hang_guard(600))
        self.assertEqual((run.returncode, run.stderr), (0, ""))
        return json.loads(run.stdout)


__all__ = ["AGENTS", "CITATION_GAP", "CatalogCase", "FIRST", "NUMBERED", "SECOND", "change", "entry",
           "inventory_digest"]
