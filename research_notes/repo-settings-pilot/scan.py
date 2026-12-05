import json,subprocess,os,collections,re
R=json.load(open("data/repos.json"));SS=os.path.abspath("ss/stay_safe")
os.makedirs("data/home",exist_ok=True);env={"HOME":os.path.abspath("data/home"),"PATH":"/usr/bin:/bin","LANG":"en_US.UTF-8"}
py="/usr/bin/python3" ;import sys;py=sys.executable
out=[];st=collections.Counter();n=0
for r in R:
    f=r.get("f") or {}
    for k,agent in (("cs","claude"),("cl","claude"),("cx","codex")):
        b=f.get(k)
        if not b: continue
        if b.get("text") is None or b.get("isTruncated"): st[k,"unreadable"]+=1;continue
        d=f"data/files/{n}";os.makedirs(d,exist_ok=True);n+=1
        p=d+("/settings.json" if agent=="claude" else "/config.toml");open(p,"w").write(b["text"])
        try:
            x=subprocess.run([py,"-I","-B",SS,"--agent",agent,"--config",os.path.abspath(p),"--format","json"],capture_output=True,text=True,env=env,cwd=d,timeout=60)
            try: rep=json.loads(x.stdout)
            except Exception: rep=None
            out.append({"repo":r["nameWithOwner"],"stars":r["stargazerCount"],"kind":k,"path":p,"rc":x.returncode,"rep":rep,"err":x.stderr[-400:]})
            st[k,x.returncode,"json" if rep else "NOJSON"]+=1
        except subprocess.TimeoutExpired: st[k,"timeout"]+=1
json.dump(out,open("data/scan.json","w"))
for k,v in sorted(st.items(),key=str): print(k,v)
for o in out:
    if not o["rep"] or "Traceback" in o["err"]: print("CRASH?",o["kind"],o["rc"],o["err"][-200:])
r=next(o["rep"] for o in out if o["rep"] and o["kind"]=="cs")
print({k:(type(v).__name__,len(v) if hasattr(v,'__len__') else v) for k,v in r.items()})
print(json.dumps(r)[:2500])
