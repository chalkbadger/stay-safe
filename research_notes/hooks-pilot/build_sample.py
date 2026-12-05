"""Assemble the full-run sample from completed star bands. Usage: python3 -I build_sample.py DATA_DIR [SIZE]"""
import json, sys, pathlib, collections
data = pathlib.Path(sys.argv[1]); size = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
repos, expected, received, short = {}, 0, 0, []
for path in sorted((data / "bands").glob("*.json")):
    band = json.loads(path.read_text())
    expected += band["expected"]; received += band["received"]
    if band["received"] != band["expected"]: short.append((path.stem, band["expected"], band["received"]))
    repos.update(band["repos"])
c = collections.Counter(); hooked = []; by_band = collections.defaultdict(lambda: [0, 0, 0])
EDGES = [(50000, None), (20000, 49999), (10000, 19999), (5000, 9999), (2000, 4999), (1000, 1999), (500, 999)]
def edge(stars): return next(f"{lo}+" if hi is None else f"{lo}-{hi}" for lo, hi in EDGES if stars >= lo)
for name, r in repos.items():
    b = by_band[edge(r["stars"])]; b[0] += 1
    c["repositories"] += 1
    if not r["has_file"]: continue
    c["with_file"] += 1; b[1] += 1
    if r["truncated"] or r["text"] is None: c["unreadable"] += 1; continue
    try: settings = json.loads(r["text"])
    except ValueError: c["does_not_parse"] += 1; continue
    if not isinstance(settings, dict): c["not_an_object"] += 1; continue
    hooks = settings.get("hooks")
    if isinstance(hooks, dict) and hooks:
        c["with_hooks"] += 1; b[2] += 1
        hooked.append((name, r))
hooked.sort(key=lambda x: (-x[1]["stars"], x[0]))
cut = hooked[size - 1][1]["stars"] if len(hooked) >= size else 0
sample = [(n, r) for n, r in hooked if r["stars"] >= cut]
rows = []
for i, (name, r) in enumerate(sample):
    n = f"{i:04d}"; folder = data / "settings" / n; folder.mkdir(parents=True, exist_ok=True)
    (folder / "settings.json").write_text(r["text"])
    rows.append({"n": n, "repo": name, "stars": r["stars"], "archived": r["archived"], "pushed": r["pushed"], "language": r["language"]})
(data / "sample.json").write_text(json.dumps(rows, indent=1))
summary = {"bands": len(list((data / "bands").glob("*.json"))), "expected": expected, "received": received, "bands_short": short,
           "unique_repositories": len(repos), **c, "sample": len(rows), "sample_star_floor": cut,
           "by_star_band": {k: {"repositories": v[0], "with_file": v[1], "with_hooks": v[2]} for k, v in by_band.items()}}
(data / "summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
