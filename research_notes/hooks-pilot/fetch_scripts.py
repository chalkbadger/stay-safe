"""List hook entries in the sampled settings and fetch the repository files they name. Read-only; nothing is run.
Resumable, four repositories at a time. Usage: python3 -I fetch_scripts.py DATA_DIR"""
import base64, json, re, subprocess, sys, pathlib, time
from concurrent.futures import ThreadPoolExecutor

SCRIPT_EXT = (".sh", ".py", ".js", ".mjs", ".cjs", ".ts", ".rb", ".ps1", ".bash", ".zsh", ".php", ".pl", ".lua", ".fish")
TOKEN = re.compile(r"(?<![\w/~$:.@-])((?:\.{1,2}/)?[\w@.+-]+(?:/[\w@.+-]+)+|[\w.+-]+\.(?:sh|py|js|mjs|cjs|ts|rb|ps1|bash|zsh))(?![\w/])")
RUNNER = re.compile(r"\b(npx|uvx|bunx|pipx run|pnpm dlx|yarn dlx|pnpx|deno run https?:|uv run --with|npm exec)\b")

def handlers(settings):
    out = []
    hooks = settings.get("hooks")
    for event, groups in hooks.items() if isinstance(hooks, dict) else []:
        for g in groups if isinstance(groups, list) else []:
            if not isinstance(g, dict): continue
            for h in g.get("hooks") or []:
                if isinstance(h, dict):
                    out.append({"event": event, "matcher": g.get("matcher"), "type": h.get("type"),
                                "text": str(h.get("command") or h.get("url") or h.get("prompt") or "")})
    return out

def paths(command):
    c = re.sub(r'"?\$\{?CLAUDE_PROJECT_DIR\}?"?/?', "./", command).replace('"', " ").replace("'", " ")
    c = re.sub(r"\$\(git rev-parse --show-toplevel[^)]*\)/?", "./", c)
    found = []
    for tok in TOKEN.findall(c):
        if tok.startswith(("http", "//")) or "://" in tok: continue
        p = (tok[2:] if tok.startswith("./") else tok).rstrip(".")
        if not p or re.fullmatch(r"\.[\w.]+", p) and "/" not in p: continue
        if p.startswith("../") or p in found: continue
        found.append(p)
    return found

def one(data, s):
    out_path = data / "hooks" / f"{s['n']}.json"
    if out_path.exists(): return
    settings = json.loads((data / "settings" / s["n"] / "settings.json").read_text())
    hs = handlers(settings)
    named, fetched = [], []
    for h in hs:
        h["runner"] = bool(RUNNER.search(h["text"])) if h["type"] in (None, "command") else False
        h["paths"] = paths(h["text"]) if h["type"] in (None, "command") else []
        for p in h["paths"]:
            if p not in named: named.append(p)
    for i, p in enumerate(named[:40]):
        rec = {"path": p, "scriptlike": p.endswith(SCRIPT_EXT) or p.startswith(".claude/")}
        for attempt in range(4):
            out = subprocess.run(["gh", "api", f"repos/{s['repo']}/contents/{p}"], capture_output=True, text=True)
            if out.returncode == 0 or "404" in out.stderr: break
            time.sleep(20 * (attempt + 1))
        if out.returncode:
            rec["status"] = "missing" if "404" in out.stderr else "error"
        else:
            blob = json.loads(out.stdout)
            if isinstance(blob, list): rec["status"] = "directory"
            elif blob.get("type") != "file" or blob.get("encoding") != "base64": rec["status"] = "not a plain file"
            else:
                folder = data / "scripts" / s["n"] / f"{i:02d}"; folder.mkdir(parents=True, exist_ok=True)
                raw = base64.b64decode(blob["content"])
                (folder / pathlib.Path(p).name).write_bytes(raw)
                rec.update(status="fetched", file=str(folder / pathlib.Path(p).name), lines=raw.count(b"\n") + 1)
        fetched.append(rec)
    out_path.write_text(json.dumps({**s, "handlers": hs, "files": fetched, "named_over_cap": max(0, len(named) - 40)}))

def main(data_dir):
    data = pathlib.Path(data_dir); (data / "hooks").mkdir(exist_ok=True)
    sample = json.loads((data / "sample.json").read_text())
    with ThreadPoolExecutor(4) as pool:
        for f in [pool.submit(one, data, s) for s in sample]: f.result()
    rows = [json.loads((data / "hooks" / f"{s['n']}.json").read_text()) for s in sample]
    (data / "hooks.json").write_text(json.dumps(rows))
    st = {}
    for r in rows:
        for x in r["files"]: st[x["status"]] = st.get(x["status"], 0) + 1
    print("repositories:", len(rows), "hook entries:", sum(len(r["handlers"]) for r in rows), "named files:", st)

main(sys.argv[1])
