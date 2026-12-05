import json,subprocess,sys,time
D=sys.argv[1]
def gql(q,v=None):
    for k in range(4):
        r=subprocess.run(["gh","api","graphql","--input","-"],input=json.dumps({"query":q,"variables":v or {}}),capture_output=True,text=True)
        try:
            j=json.loads(r.stdout)
            if j.get("data"): return j
        except Exception: pass
        time.sleep(5*(k+1))
    print("FAIL",r.stderr[:200],r.stdout[:200]);return {"data":{}}
repos={}
hi=None
while len(repos)<3000:
    q="stars:>1000 sort:stars-desc" if hi is None else f"stars:1000..{hi} sort:stars-desc"
    cur=None;before=len(repos)
    for _ in range(10):
        j=gql('query($q:String!,$c:String){search(query:$q,type:REPOSITORY,first:100,after:$c){pageInfo{hasNextPage endCursor}nodes{...on Repository{id nameWithOwner stargazerCount pushedAt isArchived primaryLanguage{name}}}}}',{"q":q,"c":cur})
        s=j["data"].get("search")
        if not s: break
        for n in s["nodes"]:
            if n: repos[n["id"]]=n; hi=n["stargazerCount"]
        if not s["pageInfo"]["hasNextPage"]: break
        cur=s["pageInfo"]["endCursor"]
    print(len(repos),hi,flush=True)
    if len(repos)==before: break
R=sorted(repos.values(),key=lambda r:-r["stargazerCount"])[:3000]
P={"cs":".claude/settings.json","cl":".claude/settings.local.json","cx":".codex/config.toml","ch":".codex/hooks.json","mcp":".mcp.json"}
f="".join(f'{k}:object(expression:"HEAD:{p}"){{...on Blob{{text isTruncated byteSize}}}} ' for k,p in P.items())
f+='cr:object(expression:"HEAD:.codex/rules"){...on Tree{entries{name object{...on Blob{text}}}}} cd:object(expression:"HEAD:.claude"){...on Tree{entries{name type}}} cm:object(expression:"HEAD:CLAUDE.md"){__typename} am:object(expression:"HEAD:AGENTS.md"){__typename} head:defaultBranchRef{target{oid}}'
missing=[]
for i in range(0,len(R),40):
    b=R[i:i+40]
    j=gql("query($i:[ID!]!){nodes(ids:$i){...on Repository{id "+f+"}}}",{"i":[r["id"] for r in b]})
    got={n["id"]:n for n in j["data"].get("nodes",[]) if n}
    for r in b:
        if r["id"] in got: r["f"]=got[r["id"]]
        else: missing.append(r["nameWithOwner"])
    if i%400==0: print("files",i,flush=True)
json.dump(R,open(D+"/repos.json","w"))
print("missing",len(missing))
for k in list(P)+["cr","cd","cm","am"]: print(k,sum(1 for r in R if r.get("f",{}).get(k)))
