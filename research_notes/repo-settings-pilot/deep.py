import json,re,collections
R={r["nameWithOwner"]:r for r in json.load(open("data/repos.json"))}
SEC=re.compile(r"(sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|xox[abp]-[\w-]{10,}|eyJ[\w-]{20,}\.[\w-]+|://[^/\s:@]+:[^/\s:@$]{4,}@|(?i:password|passwd|secret|token|api_?key)\s*[=:]\s*[\"']?[^\s\"'$<{*]{8,})")
red=lambda s:SEC.sub("[REDACTED]",s)
for n in ["shanraisshan/claude-code-best-practice","photoprism/photoprism","joewalnes/websocketd","pubkey/rxdb","Tracer-Cloud/opensre","mksglu/context-mode","gradle/gradle","streamlit/streamlit"]:
    r=R[n];d=json.loads(r["f"]["cs"]["text"]);p=d.get("permissions",{})
    print("\n##",n,r["stargazerCount"],"mode",p.get("defaultMode"),"\n allow",red(json.dumps(p.get("allow",[])))[:800],"\n deny",json.dumps(p.get("deny",[]))[:400],"\n ask",json.dumps(p.get("ask",[]))[:500])
print("\n== secret-like strings (count only)")
for n,r in R.items():
    for k in("cs","cl","cx","ch","mcp"):
        b=r.get("f",{}).get(k)
        if b and b.get("text"):
            m=SEC.findall(b["text"])
            if m: print(n,k,len(m),[x[:4]+"…" for x in m][:4])
print("\n== committed local settings")
for n,r in R.items():
    b=r["f"].get("cl")
    if b:
        d=json.loads(b["text"]);a=d.get("permissions",{}).get("allow",[]);print(n,r["stargazerCount"],len(a),"home paths" if re.search(r"/Users/|/home/|C:\\\\",b["text"]) else "",[k for k in d if k!="permissions"])
c=collections.Counter();un=[];srv=0;types=collections.Counter()
for n,r in R.items():
    b=r["f"].get("mcp")
    if not b: continue
    try: s=json.loads(b["text"]).get("mcpServers",{})
    except Exception as e: print("bad mcp",n,b["text"][:50]);continue
    for k,v in s.items():
        srv+=1;types["url" if v.get("url") else "command"]+=1
        if v.get("command") in("npx","bunx","uvx","pnpm","docker"):
            a=[str(x) for x in v.get("args",[])];pk=next((x for x in a if not x.startswith("-") and x not in("dlx","run","exec")),"")
            pinned=bool(re.search(r"(?<!^)@\d+\.\d+|==\d|sha256:",pk));c[(v["command"],"pinned" if pinned else "unpinned")]+=1
            if not pinned and v["command"]!="docker": un.append((n,pk))
print("\n== mcp.json servers",srv,types,c,"repos unpinned",len({x[0] for x in un}));print(collections.Counter(x[1] for x in un).most_common(15))
print("\n== enableAll repos")
for n in ["payloadcms/payload","getsentry/sentry","videojs/video.js","nrwl/nx","windmill-labs/windmill","shanraisshan/claude-code-best-practice"]:
    b=R[n]["f"].get("mcp");print(n,R[n]["stargazerCount"],red(json.dumps(json.loads(b["text"]).get("mcpServers",{})))[:600] if b else "no .mcp.json")
