"""For settings commits in the last 365 days, read the file at that commit and the one before it
and record whether the `hooks` object changed. Read-only. Resumable.
Usage: python3 -I hooks_diff.py DATA_DIR [count]   (count: only print how many fetches are needed)"""
import base64, hashlib, json, subprocess, sys, pathlib, time
from concurrent.futures import ThreadPoolExecutor

SINCE = "2025-12-07"
PATH = ".claude/settings.json"

def hooks_hash(repo, sha, cache):
    if sha in cache: return cache[sha]
    for attempt in range(4):
        out = subprocess.run(["gh", "api", "-X", "GET", f"repos/{repo}/contents/{PATH}", "-f", f"ref={sha}", "--jq", ".content"],
                             capture_output=True, text=True)
        if out.returncode == 0 or "404" in out.stderr: break
        time.sleep(20 * (attempt + 1))
    if out.returncode:
        v = "absent" if "404" in out.stderr else "error"
    else:
        try:
            doc = json.loads(base64.b64decode(out.stdout))
            hooks = doc.get("hooks") if isinstance(doc, dict) else None
            v = hashlib.sha256(json.dumps(hooks, sort_keys=True).encode()).hexdigest()[:16] if hooks else "none"
        except Exception:
            v = "unparsed"
    cache[sha] = v
    return v

def needed(rec):
    commits = rec["paths"].get(PATH)
    if not isinstance(commits, list): return []
    idx = [i for i, c in enumerate(commits) if c[1][:10] >= SINCE]
    return [(commits[i][0], commits[i + 1][0] if i + 1 < len(commits) else None) for i in idx]

def one(data, f):
    out_path = data / "hooksdiff" / f.name
    if out_path.exists(): return
    rec = json.loads(f.read_text())
    cache, rows = {}, []
    for sha, before in needed(rec):
        now = hooks_hash(rec["repo"], sha, cache)
        prev = hooks_hash(rec["repo"], before, cache) if before else "absent"
        rows.append({"sha": sha, "now": now, "before": prev, "changed": now != prev})
    out_path.write_text(json.dumps({"n": rec["n"], "repo": rec["repo"], "commits": rows}))

def main():
    data = pathlib.Path(sys.argv[1])
    files = sorted((data / "churn").glob("*.json"))
    if len(sys.argv) > 2:
        pairs = [needed(json.loads(f.read_text())) for f in files]
        shas = sum(len({s for p in ps for s in p if s}) for ps in pairs)
        print("settings commits in window", sum(len(p) for p in pairs), "file versions to fetch", shas,
              "repos with any", sum(1 for p in pairs if p))
        return
    (data / "hooksdiff").mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda f: one(data, f), files))
    print("done", len(list((data / "hooksdiff").glob("*.json"))))

main()
