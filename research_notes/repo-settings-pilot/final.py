import json,re,subprocess,collections
A=json.load(open("data/repos.json"));any_=set();start=set();hooks=set();cmd=set();mcp=set();auto=set();unp=set();scripts=[]
for r in A:
    n=r["nameWithOwner"];f=r["f"]
    d=json.loads(f["cs"]["text"]) if f.get("cs") else {}
    if any(f.get(k) for k in("cs","cl","cx","ch","mcp","cr")): any_.add(n)
    h=d.get("hooks") or {}
    if any(q.get("hooks") for g in h.values() for q in g): hooks.add(n)
    for e in("SessionStart","Setup"):
        for q in h.get(e,[]):
            for k in q.get("hooks",[]):
                start.add(n);c=k.get("command","");m=re.search(r"(?:\$\{?CLAUDE_PROJECT_DIR\}?\"?/)?((?:\.claude|\.agents|scripts?|tools)/[\w./-]+\.(?:sh|py|m?c?js|ts))",c)
                scripts.append((n,m.group(1) if m else None,c[:70]))
    if f.get("mcp"):
        s=json.loads(f["mcp"]["text"]).get("mcpServers",{})
        if s: mcp.add(n)
        for v in s.values():
            if v.get("command"): cmd.add(n)
print("repos",len(A),"min stars",min(r["stargazerCount"] for r in A),"pushed last 12mo",sum(r["pushedAt"]>"2025-12-07" for r in A),"archived",sum(r["isArchived"] for r in A))
print("any agent config",len(any_),"hooks",len(hooks),"sessionstart",len(start),"mcp",len(mcp),"mcp local command",len(cmd),"hooks or mcp",len(hooks|mcp),"start program at launch (startup hook or local mcp)",len(start|cmd))
g=collections.defaultdict(list)
for n,p,c in scripts:
    if not p: g[n].append("inline");continue
    t=subprocess.run(["gh","api",f"repos/{n}/contents/{p}","-H","Accept: application/vnd.github.raw"],capture_output=True,text=True).stdout
    g[n].append(("cloud-only" if re.search(r"CLAUDE_CODE_REMOTE",t) else "local")+(" installs" if re.search(r"\b(npm|pnpm|yarn|pip|uv|bun|cargo|apt(-get)?|brew) (ci|install|sync)|curl[^\n]*\|\s*(ba)?sh",t) else "")+("" if t else " MISSING"))
for n,v in g.items(): print("  ",n,v)
print("repos with every startup hook mentioning cloud check",sum(all(x.startswith("cloud") for x in v) for v in g.values()))
