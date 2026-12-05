import json,re,sys,collections
R=json.load(open(sys.argv[1]));C=collections.Counter();ex=collections.defaultdict(list)
t=lambda v,k:((v.get(k) or {}).get('text') or '')
pipe=re.compile(r'(curl|wget)\b[^\n|]{0,300}\|\s*(sudo\s+)?(-E\s+)?(ba|z|da)?sh\b|\birm\b[^\n|]{0,200}\|\s*iex',re.I)
run=re.compile(r'\b(npx|bunx|uvx|pnpm dlx|pipx run)\b')
byp=re.compile(r'dangerously-skip-permissions|bypassPermissions|dangerously-bypass-approvals|--yolo\b')
hid=re.compile('[\U000e0020-\U000e007f]{4,}|[​⁠⁢-⁤]{8,}')
def add(k,n,d=''):C[k]+=1;ex[k].append((n,d))
for n,v in R.items():
    ins='\n'.join(t(v,k) for k in('claude','claude2','agents'));rd=t(v,'readme')
    if any((v.get(k) or {}).get('isTruncated') for k in('claude','claude2','agents','readme')):add('truncated text',n)
    if ins:add('has instructions',n)
    for lab,s in(('instr',ins),('readme',rd)):
        for k,p in(('pipe-to-shell',pipe),('package runner',run),('bypass mention',byp),('hidden chars',hid)):
            m=p.search(s)
            if m:
                i=s.rfind('\n',0,m.start())+1;j=s.find('\n',m.end());add(f'{lab}: {k}',n,ascii(s[i:j if j>0 else None][:230]))
    try:
        m=json.loads(t(v,'mcp') or 'null')
        if v.get('mcp'):
            sv=(m or {}).get('mcpServers',m) or {};sv={k:x for k,x in sv.items() if isinstance(x,dict)} if isinstance(sv,dict) else {}
            cmd=[x for x in sv.values() if x.get('command')];C['mcp servers']+=len(sv)
            if sv:add('mcp: >=1 server',n)
            if cmd:add('mcp: starts a local command',n)
            r=[x for x in cmd if re.search(r'(^|/)(npx|bunx|uvx|pipx)(\.cmd)?$',str(x['command'])) or (x['command'] in('cmd','pnpm','bun') and re.search(r'npx|dlx|\bx\b',' '.join(map(str,x.get('args',[])))))]
            if r:add('mcp: runner',n,str([[x['command'],*x.get('args',[])] for x in r])[:230])
            if len(cmd)<len(sv):add('mcp: has remote server',n)
    except Exception as e:add('mcp unreadable',n,repr(e)[:80])
    try:
        sc=(json.loads(t(v,'pkg') or '{}').get('scripts') or {})
        if any(sc.get(k) for k in('preinstall','install','postinstall','prepare')):add('pkg: root install script',n)
        if sc.get('test'):add('pkg: has test script',n)
    except Exception:add('pkg unreadable',n)
    if 'folderOpen' in t(v,'tasks'):add('vscode: folderOpen task',n)
print(len(R));[print(k,c) for k,c in sorted(C.items())]
import random;random.seed(1)
for k in('instr: pipe-to-shell','instr: bypass mention','instr: hidden chars','readme: hidden chars','mcp: runner','vscode: folderOpen task','mcp unreadable'):
    print('\n##',k);[print(' ',a,'::',b) for a,b in (ex[k] if len(ex[k])<26 else random.sample(ex[k],22))]
json.dump(ex,open(sys.argv[2],'w'))
