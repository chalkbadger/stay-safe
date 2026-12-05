import subprocess,json,collections
rows=[l.rstrip("\n").split("\t") for l in open("data/danger.tsv")]
names=sorted({r[1] for r in rows});st={}
for i in range(0,len(names),80):
    b=names[i:i+80];q="{"+" ".join(f'r{j}:repository(owner:{json.dumps(n.split("/")[0])},name:{json.dumps(n.split("/")[1])}){{stargazerCount isFork}}' for j,n in enumerate(b))+"}"
    o=subprocess.run(["gh","api","graphql","-f","query="+q],capture_output=True,text=True).stdout
    d=(json.loads(o).get("data") or {}) if o else {}
    for j,n in enumerate(b):
        if d.get(f"r{j}"): st[n]=d[f"r{j}"]["stargazerCount"]
g=collections.defaultdict(dict)
for q,n,p in rows: g[q].setdefault(n,p)
for q,m in g.items():
    s=sorted(m,key=lambda n:-st.get(n,0));print("\n##",q,"repos",len(m),">=100 stars",sum(st.get(n,0)>=100 for n in m),"0-1 stars",sum(st.get(n,0)<=1 for n in m));[print("  ",st.get(n),n,m[n]) for n in s[:12]]
