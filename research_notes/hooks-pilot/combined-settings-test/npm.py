import json,sys,re,urllib.request,urllib.parse,urllib.error
R=json.load(open(sys.argv[1]));M=json.load(open(sys.argv[2]));P={}
for n,_ in M['mcp: runner']:
    sv=json.loads(R[n]['mcp']['text']);sv=sv.get('mcpServers',sv)
    for x in sv.values():
        if not isinstance(x,dict) or not x.get('command'):continue
        c=' '.join([x['command'],*map(str,x.get('args',[]))]);m=re.search(r'\b(npx|bunx|dlx)\b(.*)',c)
        if m:
            w=[a for a in m[2].split() if not a.startswith('-')]
            if w:P.setdefault(re.sub(r'(?<=.)@[^/]*$','',w[0]),[]).append((n,w[0]))
        elif 'uvx' in c:print('uvx',n,c[:140])
for p,u in sorted(P.items()):
    if not re.fullmatch(r'(@[\w.-]+/)?[\w.-]+',p):print('SKIP',p,u);continue
    try:
        d=json.load(urllib.request.urlopen('https://registry.npmjs.org/'+urllib.parse.quote(p,safe='@'),timeout=30));s='ok '+str(d.get('dist-tags',{}).get('latest'))+(' UNPUBLISHED' if 'unpublished' in d.get('time',{}) else '')
    except urllib.error.HTTPError as e:s='HTTP %d'%e.code
    except Exception as e:s=repr(e)[:60]
    print(s,'|',p,'|',sorted({b for _,b in u}),'|',[a for a,_ in u])
