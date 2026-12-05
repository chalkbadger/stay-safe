import json,glob,sys,re
R=json.load(open(sys.argv[1]));M=json.load(open(sys.argv[2]));S=lambda k:{a for a,_ in M.get(k,[])}
T={k:v['text'] for b in glob.glob(sys.argv[3]+'/*.json') for k,v in json.load(open(b))['repos'].items() if v['has_file']}
nohook=set();nog=set();bad=set()
for n,t in T.items():
    try:d=json.loads((t or '').lstrip('﻿'));assert isinstance(d,dict)
    except Exception:bad.add(n);continue
    h=d.get('hooks') if isinstance(d.get('hooks'),dict) else {}
    p=d.get('permissions') if isinstance(d.get('permissions'),dict) else {}
    if not any(h.values()):nohook.add(n)
    if not(p.get('deny') or p.get('ask') or h.get('PreToolUse')):nog.add(n)
loc=S('mcp: starts a local command');run=S('mcp: runner')
print('instr any',sum(any(v.get(k) for k in('claude','claude2','agents')) for v in R.values()))
print('bad',bad,'nohook',len(nohook),'nohook&local mcp',len(nohook&loc),'nohook&runner',len(nohook&run),'noguard&local',len(nog&loc),'noguard&any mcp',len(nog&S('mcp: >=1 server')))
print('readme or instr pipe',len(S('readme: pipe-to-shell')|S('instr: pipe-to-shell')),'noguard & readme pipe',len(nog&S('readme: pipe-to-shell')))
for n in sorted(run):
    sv=json.loads(R[n]['mcp']['text']);sv=sv.get('mcpServers',sv)
    print(n,'|',[' '.join([x['command'],*map(str,x.get('args',[]))])[:110] for x in sv.values() if isinstance(x,dict) and x.get('command')])
b=open(sys.argv[4]).read()
print('\nTRIAL');[print(n,'mcp-local',n in loc,'runner',n in run,'noguard',n in nog,'readme-pipe',n in S('readme: pipe-to-shell'),'install',n in S('pkg: root install script')) for n in T if re.search(r'(?<![\w/-])'+re.escape(n)+r'(?![\w-])',b)]
