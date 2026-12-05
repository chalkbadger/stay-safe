"""Tally how often each sampled repository's hooks changed. Usage: python3 -I churn_tally.py DATA_DIR [OUT.json]"""
import json, sys, pathlib, statistics, collections, datetime

END, W90, W365 = "2026-12-07", "2026-09-08", "2025-12-07"
PATH = ".claude/settings.json"
BANDS = [(50000, "50,000+"), (20000, "20,000-49,999"), (10000, "10,000-19,999"), (5000, "5,000-9,999"),
         (2000, "2,000-4,999"), (1000, "1,000-1,999"), (500, "500-999")]
day = lambda s: datetime.date.fromisoformat(s)
band = lambda stars: next(label for floor, label in BANDS if stars >= floor)
bot = lambda c: c[2].endswith("[bot]") or c[3].endswith("[bot]")

def pct(xs, q):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None

def main():
    data = pathlib.Path(sys.argv[1])
    rows, problems = [], collections.Counter()
    for f in sorted((data / "churn").glob("*.json")):
        rec = json.loads(f.read_text())
        dpath = data / "hooksdiff" / f.name
        diff = {c["sha"]: c for c in json.loads(dpath.read_text())["commits"]} if dpath.exists() else {}
        settings = rec["paths"].get(PATH)
        if not isinstance(settings, list) or not settings:
            problems["no settings history"] += 1; continue
        script = {}
        for p, commits in rec["paths"].items():
            if p == PATH: continue
            if not isinstance(commits, list): problems["script history missing"] += 1; continue
            for c in commits: script[c[0]] = c
        first = min(c[1][:10] for c in settings)
        r = {"n": rec["n"], "repo": rec["repo"], "stars": rec["stars"], "band": band(rec["stars"]), "first": first,
             "scripts": len(rec["paths"]) - 1}
        for name, start in (("90", W90), ("365", W365)):
            inwin = lambda c: start <= c[1][:10] <= END
            changes = {s: c for s, c in script.items() if inwin(c)}
            quiet = 0
            for c in settings:
                if not inwin(c) or c[0] in changes: continue
                d = diff.get(c[0])
                if d is None: problems["settings commit not compared"] += 1; continue
                if d["now"] == "error" or d["before"] == "error": problems["settings version unread"] += 1; continue
                if d["changed"]: changes[c[0]] = c
                else: quiet += 1
            r["c" + name] = len(changes)
            r["days" + name] = len({c[1][:10] for c in changes.values()})
            r["quiet" + name] = quiet
            r["bot" + name] = sum(1 for c in changes.values() if bot(c))
            r["script_only" + name] = sum(1 for s in changes if s in script)
        exposure = (day(END) - max(day(W365), day(first))).days + 1
        r["exposure_days"] = max(exposure, 0)
        r["full90"] = first <= W90
        r["rate"] = r["c365"] / (exposure / 30.44) if exposure >= 30 else None
        rows.append(r)

    full = [r for r in rows if r["full90"]]
    rated = [r for r in rows if r["rate"] is not None]
    def block(rs):
        f90 = [r for r in rs if r["full90"]]
        rt = [r["rate"] for r in rs if r["rate"] is not None]
        return {"repos": len(rs), "existed_all_90_days": len(f90),
                "no_change_90": sum(1 for r in f90 if r["c90"] == 0),
                "changes_90": sum(r["c90"] for r in rs), "change_days_90": sum(r["days90"] for r in rs),
                "median_rate_per_month": round(statistics.median(rt), 2) if rt else None,
                "p90_rate_per_month": round(pct(rt, .9), 2) if rt else None}
    top = sorted((r["c90"] for r in rows), reverse=True)
    k = max(1, len(rows) // 10)
    out = {"windows": {"end": END, "90": W90, "365": W365}, "problems": dict(problems),
           "all": block(rows),
           "rate_percentiles_per_month": {q: round(pct([r["rate"] for r in rated], float(q)), 2) for q in ("0.25", "0.5", "0.75", "0.9", "0.95", "0.99")},
           "rate_max": round(max(r["rate"] for r in rated), 1), "repos_with_rate": len(rated),
           "c90_buckets_full90": dict(sorted(collections.Counter(
               "0" if r["c90"] == 0 else "1-2" if r["c90"] <= 2 else "3-9" if r["c90"] <= 9 else "10-29" if r["c90"] <= 29 else "30+" for r in full).items())),
           "changes_365": sum(r["c365"] for r in rows), "change_days_365": sum(r["days365"] for r in rows),
           "quiet_settings_commits_90": sum(r["quiet90"] for r in rows), "quiet_settings_commits_365": sum(r["quiet365"] for r in rows),
           "bot_changes_90": sum(r["bot90"] for r in rows), "bot_changes_365": sum(r["bot365"] for r in rows),
           "repos_with_bot_change_365": sum(1 for r in rows if r["bot365"]),
           "script_changes_90": sum(r["script_only90"] for r in rows),
           "top_tenth_share_of_changes_90": round(sum(top[:k]) / max(1, sum(top)), 3),
           "by_band": {label: block([r for r in rows if r["band"] == label]) for _, label in BANDS},
           "settings_first_commit_by_quarter": dict(sorted(collections.Counter(
               f"{r['first'][:4]}Q{(int(r['first'][5:7]) - 1) // 3 + 1}" for r in rows).items())),
           "median_exposure_days_365": statistics.median(r["exposure_days"] for r in rows)}
    print(json.dumps(out, indent=1))
    if len(sys.argv) > 2:
        pathlib.Path(sys.argv[2]).write_text(json.dumps({"totals": out, "repos": rows}, indent=1))

main()
