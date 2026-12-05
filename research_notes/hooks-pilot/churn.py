"""List the commits that touched each sampled repository's settings file and hook scripts.
Read-only: commit ids, dates and author names. Resumable, four repositories at a time.
Usage: python3 -I churn.py DATA_DIR"""
import json, subprocess, sys, pathlib, time
from concurrent.futures import ThreadPoolExecutor

JQ = '.[] | [.sha, .commit.committer.date, (.author.login // ""), (.commit.author.name // ""), (.parents | length)] | @tsv'

def history(repo, path):
    for attempt in range(5):
        out = subprocess.run(["gh", "api", "-X", "GET", f"repos/{repo}/commits", "-f", f"path={path}",
                              "-F", "per_page=100", "--paginate", "--jq", JQ], capture_output=True, text=True)
        if out.returncode == 0:
            return [line.split("\t") for line in out.stdout.splitlines() if line]
        if "404" in out.stderr or "409" in out.stderr:
            return None
        time.sleep(30 * (attempt + 1))
    return "error"

def one(data, s):
    out_path = data / "churn" / f"{s['n']}.json"
    if out_path.exists(): return
    paths = [".claude/settings.json"] + [f["path"] for f in s["files"] if f["status"] == "fetched"]
    rec = {"n": s["n"], "repo": s["repo"], "stars": s["stars"], "paths": {}}
    for p in dict.fromkeys(paths):
        rec["paths"][p] = history(s["repo"], p)
    out_path.write_text(json.dumps(rec))

def main():
    data = pathlib.Path(sys.argv[1])
    (data / "churn").mkdir(exist_ok=True)
    sample = json.loads((data / "hooks.json").read_text())
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda s: one(data, s), sample))
    done = list((data / "churn").glob("*.json"))
    errors = sum(1 for f in done for v in json.loads(f.read_text())["paths"].values() if v == "error")
    print("repositories", len(done), "paths with errors", errors)

main()
