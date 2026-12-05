import json,collections,re,tomllib
S=json.load(open("data/scan.json"));C=collections.Counter
def top(t,c,n=25): print("\n##",t);[print(f"{v:4} {str(k)[:230]}") for k,v in c.most_common(n)]
for kind in ("cs","cl","cx"):
    g=C();rk=C()
    for o in S:
        if o["kind"]!=kind: continue
        for x in {re.sub(r"settings-1|config-1|\d+","N",json.dumps(q) if not isinstance(q,str) else q) for q in o["rep"]["inspection_gaps"]}: g[x]+=1
        for x in {q["rule"] for q in o["rep"]["risks"]}: rk[x]+=1
        if not o["rep"]["risks"]: rk["(none)"]+=1
    top(kind+" gaps (files)",g,22);top(kind+" risks (files)",rk)
keys=C();mode=C();tool=C();bash=C();ev=C();ht=C();bad=[];flags=collections.defaultdict(list);bare=C();env=C();n=0;hookrepos=0;start=[]
for o in S:
    if o["kind"] not in("cs",): continue
    t=open(o["path"]).read()
    try: d=json.loads(t)
    except Exception as e: bad.append((o["repo"],str(e)[:60],t[:60] if len(t)<80 else "")); continue
    n+=1
    for k in d: keys[k]+=1
    p=d.get("permissions") or {}; 
    for k in p: keys["permissions."+k]+=1
    if p.get("defaultMode"): mode[p["defaultMode"]]+=1;flags["mode:"+p["defaultMode"]].append(o["repo"])
    al=[a for a in p.get("allow",[]) if isinstance(a,str)]
    b=set();tt=set()
    for a in al:
        m=re.match(r"(\w+)(?:\((.*)\))?$",a,re.S);tn=m.group(1) if m else a[:20]
        if tn.startswith("mcp__"): tn="mcp__*"
        tt.add(tn+("" if m and m.group(2) else " (bare)"))
        if m and tn=="Bash":
            c=(m.group(2) or "*").strip();b.add(" ".join(re.split(r"[ :]+",c)[:2]))
            if c in("*",":*","") : flags["Bash anything"].append(o["repo"])
            w=re.split(r"[ :]+",c)
            wild="*" in c
            if wild and re.match(r"(python3?|node|bash|sh|zsh|npx|bunx|uvx|ruby|perl|deno|eval|xargs|env|sudo)(:| ?\*|:\*)",c): flags["interpreter wildcard"].append(o["repo"]+" "+c[:30])
            if wild and re.match(r"(rm|curl|wget|ssh|scp|docker|kubectl|gh|aws|gcloud|terraform)\b",c) and len([x for x in w if x and x!="*"])<=1: flags["whole-tool wildcard"].append(o["repo"]+" "+c[:30])
            if wild and re.match(r"git( push|:\*| \*|:)",c): flags["git push/any"].append(o["repo"]+" "+c[:30])
    for x in tt: tool[x]+=1
    for x in b: bash[x]+=1
    h=d.get("hooks") or {}
    es=set()
    if isinstance(h,dict):
        for e,gr in h.items():
            for q in gr if isinstance(gr,list) else []:
                for hk in (q.get("hooks") or []) if isinstance(q,dict) else []:
                    es.add(e);ht[hk.get("type")]+=1
                    if e in("SessionStart","Setup","InstructionsLoaded"): start.append((o["repo"],e,re.sub(r"(?i)(token|key|secret)=\S+",r"\1=…",str(hk.get("command",""))[:150])))
    hookrepos+=bool(es)
    for e in es: ev[e]+=1
    for k in (d.get("env") or {}): env[k]+=1
    for k in("enableAllProjectMcpServers","apiKeyHelper","statusLine","extraKnownMarketplaces","enabledPlugins","sandbox","fileSuggestion","skipDangerousModePermissionPrompt","awsAuthRefresh"):
        if d.get(k): flags[k].append(o["repo"]+(" "+json.dumps(d[k])[:160] if k in("sandbox",) else ""))
print("\nparsed",n,"with hooks",hookrepos,"BAD",bad)
for t,c in(("top-level keys",keys),("defaultMode",mode),("allowed tools",tool),("Bash prefixes",bash),("hook events",ev),("hook types",ht),("env names",env)): top(t,c,32)
for k,v in flags.items(): print("\n!!",k,len(set(x.split()[0] for x in v)),v[:24])
print("\nSTART hooks",len({s[0] for s in start}));[print("  ",s) for s in start]
print("\nCODEX")
for o in S:
    if o["kind"]!="cx": continue
    try: d=tomllib.loads(open(o["path"]).read())
    except Exception as e: print(o["repo"],"BAD",e);continue
    print(o["repo"],list(d),{k:d[k] for k in("approval_policy","sandbox_mode","default_permissions") if k in d},"mcp",list(d.get("mcp_servers",{})))
