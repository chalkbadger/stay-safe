"""Census of public non-fork repositories by star band, collecting root .claude/settings.json where present.
Read-only and resumable: one JSON file per completed band. Usage: python3 -I walk_bands.py DATA_DIR FLOOR [WORKERS]"""
import json, subprocess, sys, time, pathlib, threading
from concurrent.futures import ThreadPoolExecutor

COUNT = "query($q:String!){search(query:$q,type:REPOSITORY,first:1){repositoryCount}}"
PAGE = """query($q:String!,$after:String,$n:Int!){search(query:$q,type:REPOSITORY,first:$n,after:$after){repositoryCount
 pageInfo{hasNextPage endCursor}
 nodes{... on Repository{nameWithOwner stargazerCount isArchived pushedAt primaryLanguage{name}
  object(expression:"HEAD:.claude/settings.json"){... on Blob{text byteSize isTruncated}}}}}}"""
lock = threading.Lock()

def gql(query, **variables):
    args = ["gh", "api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        if v is not None: args += ["-F" if isinstance(v, int) else "-f", f"{k}={v}"]
    last = ""
    for attempt in range(8):
        out = subprocess.run(args, capture_output=True, text=True)
        last = (out.stderr or out.stdout)[:300]
        if out.returncode == 0:
            try:
                d = json.loads(out.stdout)
                if d.get("data") and d["data"].get("search") and not d.get("errors"): return d["data"]["search"]
            except ValueError:
                pass
        time.sleep(60 if "secondary rate limit" in last.lower() or "abuse" in last.lower() else 6 * (attempt + 1))
    raise RuntimeError("GraphQL failed: " + last)

def q(lo, hi): return f"fork:false sort:stars-desc stars:{lo}..{hi}" if hi else f"fork:false sort:stars-desc stars:>={lo}"

def bands(lo, hi, out):
    n = gql(COUNT, q=q(lo, hi))["repositoryCount"]
    if n <= 1000 or (hi and lo >= hi):
        out.append((lo, hi, n)); return
    top = hi or 600000
    mid = (lo + top) // 2
    bands(mid + 1, hi, out); bands(lo, mid, out)

def walk_band(data, lo, hi, expected):
    path = data / "bands" / f"{lo}-{hi or 'top'}.json"
    if path.exists(): return
    repos, after, size = {}, None, 100
    while True:
        try:
            page = gql(PAGE, q=q(lo, hi), after=after, n=size)
        except RuntimeError:
            if size == 100: size = 25; continue
            raise
        for node in page["nodes"]:
            if not node: continue
            blob = node.get("object") or {}
            repos[node["nameWithOwner"]] = {"stars": node["stargazerCount"], "archived": node["isArchived"], "pushed": (node["pushedAt"] or "")[:10],
                "language": (node.get("primaryLanguage") or {}).get("name"),
                "text": blob.get("text"), "truncated": bool(blob.get("isTruncated")), "has_file": "byteSize" in blob}
        if not page["pageInfo"]["hasNextPage"]: break
        after = page["pageInfo"]["endCursor"]
    path.write_text(json.dumps({"lo": lo, "hi": hi, "expected": expected, "received": len(repos), "repos": repos}))
    with lock:
        print(f"band {lo}-{hi or 'top'} expected={expected} received={len(repos)} with_file={sum(r['has_file'] for r in repos.values())}", flush=True)

def main(data_dir, floor, workers=4):
    data = pathlib.Path(data_dir); (data / "bands").mkdir(parents=True, exist_ok=True)
    plan_path = data / f"plan-{floor}.json"
    if plan_path.exists(): plan = json.loads(plan_path.read_text())
    else:
        plan = []; bands(floor, None, plan); plan_path.write_text(json.dumps(plan))
    print(f"bands={len(plan)} repositories expected={sum(b[2] for b in plan)}", flush=True)
    with ThreadPoolExecutor(workers) as pool:
        for f in [pool.submit(walk_band, data, *b) for b in plan]: f.result()
    print("done", flush=True)

main(sys.argv[1], int(sys.argv[2]), *(int(a) for a in sys.argv[3:4]))
