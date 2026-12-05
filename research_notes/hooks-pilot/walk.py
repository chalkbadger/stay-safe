"""Walk GitHub repositories by stars and collect root .claude/settings.json files that configure hooks.
Read-only. Usage: python3 -I walk.py DATA_DIR [TARGET] [MAX_WALKED]"""
import json, subprocess, sys, time, pathlib

QUERY = """query($q:String!,$after:String){search(query:$q,type:REPOSITORY,first:50,after:$after){
 pageInfo{hasNextPage endCursor}
 nodes{... on Repository{nameWithOwner stargazerCount isArchived pushedAt
  primaryLanguage{name}
  object(expression:"HEAD:.claude/settings.json"){... on Blob{text byteSize isTruncated}}}}}}"""

def gql(q, after):
    args = ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"q={q}"]
    if after: args += ["-f", f"after={after}"]
    for attempt in range(5):
        out = subprocess.run(args, capture_output=True, text=True)
        if out.returncode == 0:
            try:
                return json.loads(out.stdout)["data"]["search"]
            except (ValueError, KeyError, TypeError):
                pass
        time.sleep(8 * (attempt + 1))
    raise SystemExit("GraphQL failed: " + (out.stderr or out.stdout)[:300])

def main(data_dir, target=100, max_walked=20000):
    data = pathlib.Path(data_dir); state_path = data / "walk.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {
        "hi": None, "seen": [], "walked": 0, "with_file": 0, "unparsed": 0, "truncated": 0, "sample": [], "files_no_hooks": []}
    seen = set(state["seen"])
    while len(state["sample"]) < target and state["walked"] < max_walked:
        q = "fork:false sort:stars-desc " + (f"stars:<={state['hi']}" if state["hi"] else "stars:>1000")
        after, low = None, None
        while len(state["sample"]) < target and state["walked"] < max_walked:
            page = gql(q, after)
            for node in page["nodes"]:
                if not node or node["nameWithOwner"] in seen: continue
                seen.add(node["nameWithOwner"]); state["walked"] += 1
                low = node["stargazerCount"]
                blob = node.get("object")
                if not blob or blob.get("text") is None: continue
                state["with_file"] += 1
                if blob.get("isTruncated"): state["truncated"] += 1; continue
                try:
                    settings = json.loads(blob["text"])
                except ValueError:
                    state["unparsed"] += 1; continue
                row = {"repo": node["nameWithOwner"], "stars": node["stargazerCount"], "archived": node["isArchived"],
                       "pushed": node["pushedAt"][:10], "language": (node.get("primaryLanguage") or {}).get("name")}
                hooks = settings.get("hooks") if isinstance(settings, dict) else None
                if isinstance(hooks, dict) and hooks:
                    if len(state["sample"]) >= target: continue
                    n = f"{len(state['sample']):03d}"
                    folder = data / "settings" / n; folder.mkdir(parents=True, exist_ok=True)
                    (folder / "settings.json").write_text(blob["text"])
                    state["sample"].append({**row, "n": n})
                else:
                    state["files_no_hooks"].append(row)
            if not page["pageInfo"]["hasNextPage"]: break
            after = page["pageInfo"]["endCursor"]
            time.sleep(0.4)
        if low is None or low == state["hi"]: break
        state["hi"] = low
        state["seen"] = sorted(seen)
        state_path.write_text(json.dumps(state))
        print(f"walked={state['walked']} stars<={low} with_file={state['with_file']} hooks={len(state['sample'])}", flush=True)
    state["seen"] = sorted(seen)
    state_path.write_text(json.dumps(state))
    print(f"done walked={state['walked']} with_file={state['with_file']} unparsed={state['unparsed']} truncated={state['truncated']} hooks={len(state['sample'])}")

main(sys.argv[1], *(int(a) for a in sys.argv[2:4]))
