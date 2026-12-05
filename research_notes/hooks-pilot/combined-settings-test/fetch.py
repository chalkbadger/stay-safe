import json,glob,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
bands,out=sys.argv[1:]
names=sorted({k for b in glob.glob(bands+'/*.json') for k,v in json.load(open(b))['repos'].items() if v['has_file']})
F={'mcp':'.mcp.json','claude':'CLAUDE.md','claude2':'.claude/CLAUDE.md','agents':'AGENTS.md','readme':'README.md','pkg':'package.json','tasks':'.vscode/tasks.json'}
frag='oid:object(expression:"HEAD"){oid} '+' '.join(f'{a}:object(expression:"HEAD:{p}"){{...on Blob{{text byteSize isTruncated}}}}' for a,p in F.items())
def go(ch):
    q='query{'+' '.join(f'r{i}:repository(owner:{json.dumps(n.split("/")[0])},name:{json.dumps(n.split("/")[1])}){{{frag}}}' for i,n in enumerate(ch))+'}'
    for a in range(5):
        o=subprocess.run(['gh','api','graphql','-f','query='+q],capture_output=True,text=True)
        try:
            d=json.loads(o.stdout).get('data')
            if d:return {n:d.get(f'r{i}') for i,n in enumerate(ch)}
        except ValueError:pass
        time.sleep(8*(a+1))
    if len(ch)>1:return {**go(ch[:len(ch)//2]),**go(ch[len(ch)//2:])}
    return {ch[0]:None}
R={}
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(go,[names[i:i+15] for i in range(0,len(names),15)]):R.update(r)
json.dump(R,open(out,'w'));print(len(R),'missing',sum(v is None for v in R.values()),{a:sum(bool(v and v.get(a)) for v in R.values()) for a in F})
