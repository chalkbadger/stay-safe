"""Run stay-safe on each sampled settings file and tally its report.
Counts hook entries of every type by the catalog's hook kind, and compares them with the survey's own parse.
Usage: python3 -I scan.py REPO_ROOT DATA_DIR"""
import json, re, subprocess, sys, pathlib, collections
HANDLER = re.compile(r"^(\w+): matcher group \d+, hook \d+")
ABSENT_MODE = "permissions.defaultMode is absent"

def hook_tally(report):
    found = collections.Counter()
    for entry in report["catalog"]:
        if entry.get("kind") != "hook": continue
        for note in entry["observations"]:
            if HANDLER.match(note):
                found["skipped" if "so Claude Code skips it" in note else "reported"] += 1
                found["type:" + (entry["name"].partition(".")[2] or "command")] += 1
    return found

def category(parsed, hooks):
    if parsed: return "has hooks"
    return "empty hook list" if all(v == [] for v in hooks.values()) else "malformed hooks"

def main():
    repo_root, data = sys.argv[1], pathlib.Path(sys.argv[2])
    parsed = {r["n"]: len(r["handlers"]) for r in json.loads((data / "hooks.json").read_text())}
    rows, failures, rules, gaps, types = [], [], collections.Counter(), collections.Counter(), collections.Counter()
    for s in json.loads((data / "sample.json").read_text()):
        path = data / "settings" / s["n"] / "settings.json"
        run = subprocess.run([sys.executable, "-I", "-B", "stay_safe", "--agent", "claude", "--config", str(path), "--format", "json"],
                             cwd=repo_root, capture_output=True, text=True)
        try: rep = json.loads(run.stdout)
        except ValueError: failures.append(s["n"]); continue
        t = hook_tally(rep)
        found = sorted({r["rule"] for r in rep["risks"]})
        rules.update(found)
        gaps.update({g.split(": ", 1)[-1][:110] for g in rep["inspection_gaps"]})
        types.update({k: v for k, v in t.items() if k.startswith("type:")})
        absent = [g for g in rep["inspection_gaps"] if ABSENT_MODE in g]
        rows.append({"n": s["n"], "exit": run.returncode, "rules": found, "gaps": len(rep["inspection_gaps"]),
                     "absent_mode": bool(absent), "only_absent_mode": bool(absent) and len(absent) == len(rep["inspection_gaps"]),
                     "category": category(parsed[s["n"]], json.loads(path.read_text())["hooks"]),
                     "parsed": parsed[s["n"]], "reported": t["reported"], "skipped": t["skipped"]})
    (data / "scan.json").write_text(json.dumps(rows, indent=1))
    has = [r for r in rows if r["category"] == "has hooks"]
    total = {"files": len(rows), "no_report": failures, "exit": dict(collections.Counter(r["exit"] for r in rows)),
             "files_by_category": dict(collections.Counter(r["category"] for r in rows)),
             "files_every_hook_in_report": sum(r["reported"] + r["skipped"] == r["parsed"] for r in has),
             "files_no_hook_in_report": sum(not r["reported"] + r["skipped"] for r in has),
             "files_count_differs": [r["n"] for r in has if r["reported"] + r["skipped"] != r["parsed"]],
             "hooks_parsed": sum(r["parsed"] for r in rows), "hooks_reported": sum(r["reported"] for r in rows),
             "hooks_reported_as_skipped": sum(r["skipped"] for r in rows), "hooks_in_report_by_type": dict(types),
             "files_absent_mode_gap": sum(r["absent_mode"] for r in rows), "files_only_absent_mode_gap": sum(r["only_absent_mode"] for r in rows),
             "rules_files": dict(rules.most_common()), "gap_kinds_files": dict(gaps.most_common(10))}
    (data / "scan-totals.json").write_text(json.dumps(total, indent=1))
    print(json.dumps(total, indent=1))

if __name__ == "__main__": main()
