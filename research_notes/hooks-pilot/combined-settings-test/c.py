import json,glob,sys,collections
C=collections.Counter();modes=collections.Counter();n=0;bad=0
T={}
for b in glob.glob(sys.argv[1]+'/*.json'):
  for k0,v in json.load(open(b))['repos'].items():
    if v['has_file']:T[k0]=v['text']
print('files',len(T))
for r0,t in T.items():
    try:d=json.loads((t or '').lstrip('\ufeff'))
    except Exception:bad+=1;continue
    if not isinstance(d,dict):bad+=1;continue
    n+=1
    p=d.get('permissions');p=p if isinstance(p,dict) else {}
    a,k,y=[bool(p.get(x)) for x in('allow','ask','deny')]
    C['allow']+=a;C['ask']+=k;C['deny']+=y;C['no deny, no ask']+=not(k or y)
    C['allow list, no deny/ask']+=a and not(k or y)
    C['disableBypass']+=p.get('disableBypassPermissionsMode')=='disable'or d.get('disableBypassPermissionsMode')=='disable'
    modes[str(p.get('defaultMode'))]+=1
    h=d.get('hooks');h=h if isinstance(h,dict) else {}
    pre=bool(h.get('PreToolUse'));C['PreToolUse']+=pre;C['no deny/ask/PreToolUse']+=not(k or y or pre)
    sb=d.get('sandbox');C['sandbox enabled']+=isinstance(sb,dict) and sb.get('enabled') is True
    C['enableAllProjectMcp']+=d.get('enableAllProjectMcpServers') is True
    C['disableAllHooks key']+='disableAllHooks' in d
print(n,bad,dict(C),dict(modes))
