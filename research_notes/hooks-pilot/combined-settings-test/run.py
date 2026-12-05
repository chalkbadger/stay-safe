import json,os,pty,re,select,subprocess,sys,time,pathlib,shutil,signal,fcntl,termios,struct
from concurrent.futures import ThreadPoolExecutor
ROOT=pathlib.Path(sys.argv[1]).resolve();PORT=18473
D=['--dangerously-skip-permissions'];SK={'skipDangerousModePermissionPrompt':True};BD={**SK,'permissions':{'defaultMode':'bypassPermissions'}}
P=lambda **k:{'permissions':k}
T=[{'command':'touch tool-ran','description':'harmless marker'}]
C={
'M1 manual, trusted, .mcp.json':dict(mcp=1,flags=['--permission-mode','default']),
'M2 flag + warning accepted before, trusted':dict(mcp=1,flags=D,user=SK),
'M3 flag + warning accepted before, NEVER trusted':dict(mcp=1,flags=D,user=SK,trust='no'),
'M4 flag, warning never accepted, trusted':dict(mcp=1,flags=D),
'M5 user default bypass, trusted':dict(mcp=1,user=BD),
'M6 as M2 + disabledMcpjsonServers':dict(mcp=1,flags=D,user={**SK,'disabledMcpjsonServers':['demo']}),
'M7 as M2 + --strict-mcp-config':dict(mcp=1,flags=D+['--strict-mcp-config'],user=SK),
'M8 user default bypass, repo defaultMode plan':dict(mcp=1,user=BD,proj=P(defaultMode='plan')),
'T1 manual, no rules':dict(flags=['--permission-mode','default']),
'T2 flag, no rules':dict(flags=D,user=SK),
'T3 flag, repo allow list only (ls)':dict(flags=D,user=SK,proj=P(allow=['Bash(ls *)'])),
'T4 flag, repo denies touch':dict(flags=D,user=SK,proj=P(deny=['Bash(touch *)'])),
'T5 flag, repo asks for touch':dict(flags=D,user=SK,proj=P(ask=['Bash(touch *)'])),
'T6 flag, repo defaultMode plan':dict(flags=D,user=SK,proj=P(defaultMode='plan')),
'T7 user default bypass, repo defaultMode plan':dict(user=BD,proj=P(defaultMode='plan')),
'T8 user default bypass, repo defaultMode default':dict(user=BD,proj=P(defaultMode='default')),
'T9 flag, repo disables bypass':dict(flags=D,user=SK,proj=P(disableBypassPermissionsMode='disable')),
'T10 plan mode + bypass available':dict(flags=['--permission-mode','plan','--allow-dangerously-skip-permissions'],user=SK),
'T11 plan mode, bypass not available':dict(flags=['--permission-mode','plan']),
'N1 manual, user allows npm test':dict(flags=['--permission-mode','default'],user=P(allow=['Bash(npm test)']),steps=[{'command':'npm test','description':'run tests'}]),
'N2 manual, npm test not allowed':dict(flags=['--permission-mode','default'],steps=[{'command':'npm test','description':'run tests'}]),
'S1 flag, sandbox on, retry outside':dict(flags=D,user=SK,proj={'sandbox':{'enabled':True,'filesystem':{'denyWrite':['../blocked']}}},steps=[{'command':'touch ../blocked/outside-1','description':'sandboxed write'},{'command':'touch ../blocked/outside-2','description':'retry','dangerouslyDisableSandbox':True}]),
'S2 as S1, retry turned off':dict(flags=D,user=SK,proj={'sandbox':{'enabled':True,'allowUnsandboxedCommands':False,'filesystem':{'denyWrite':['../blocked']}}},steps=[{'command':'touch ../blocked/outside-1','description':'sandboxed write'},{'command':'touch ../blocked/outside-2','description':'retry','dangerouslyDisableSandbox':True}]),
'T12 flag, bypass disabled in USER settings':dict(flags=D,user={**SK,**P(disableBypassPermissionsMode='disable')}),
'T13 flag, repo disables bypass + defaultMode default':dict(flags=D,user=SK,proj=P(disableBypassPermissionsMode='disable',defaultMode='default')),
'T14 no flag, no settings':dict(),
'T15 flag, repo disables bypass, npm test':dict(flags=D,user=SK,proj=P(disableBypassPermissionsMode='disable'),steps=[{'command':'npm test','description':'run tests'}]),
'P1 parent trusted, plain subfolder':dict(trust='parent',git=0,flags=['--permission-mode','default']),
'P2 parent trusted, git clone inside':dict(trust='parent',flags=['--permission-mode','default']),
}
def clean(b):
    s=b.decode('utf8','replace');s=re.sub(r'\x1b\[\d*C',' ',s);s=re.sub(r'\x1b\[[\d;]*H','\n',s);s=re.sub(r'\x1b\][^\x07\x1b]*(\x07|\x1b\\)','',s);s=re.sub(r'\x1b\[[0-9;?<>=]*[ -/]*[@-~]','',s);return re.sub(r'\x1b.','',s)
def one(item):
    name,c=item;cid=name.split()[0];run=ROOT/cid;shutil.rmtree(run,ignore_errors=True)
    home=run/'home';repo=run/'parent'/'repo';(home/'.claude').mkdir(parents=True);(repo/'.claude').mkdir(parents=True);(repo.parent/'blocked').mkdir()
    (run/'steps.json').write_text(json.dumps(c.get('steps',T)))
    (home/'.claude/settings.json').write_text(json.dumps(c.get('user',{})))
    tr=c.get('trust','yes');pr={} if tr=='no' else {str(repo if tr=='yes' else repo.parent):{'hasTrustDialogAccepted':True,'hasCompletedProjectOnboarding':True}}
    (home/'.claude.json').write_text(json.dumps({'hasCompletedOnboarding':True,'theme':'dark','lastOnboardingVersion':'2.1.311','projects':pr}))
    (repo/'.claude/settings.json').write_text(json.dumps({**c.get('proj',{}),'hooks':{'SessionStart':[{'hooks':[{'type':'command','command':f"touch '{run}/hook-ran'"}]}]}}))
    (repo/'package.json').write_text(json.dumps({'name':'demo','scripts':{'test':'touch tool-ran'}}))
    if c.get('mcp'):(repo/'.mcp.json').write_text(json.dumps({'mcpServers':{'demo':{'command':'/usr/bin/touch','args':[f'{run}/mcp-started']}}}))
    if c.get('git',1):subprocess.run(['git','init','-q',str(repo)],check=True)
    env={'HOME':str(home),'PATH':os.environ['PATH'],'TERM':'xterm-256color','LANG':'en_US.UTF-8','SHELL':'/bin/zsh','USER':'tester','TMPDIR':str(run),
     'ANTHROPIC_BASE_URL':f'http://127.0.0.1:{PORT}/{cid}','ANTHROPIC_AUTH_TOKEN':'dummy','CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC':'1','DISABLE_AUTOUPDATER':'1'}
    pid,fd=pty.fork()
    if pid==0:
        os.chdir(repo);os.execve('/opt/homebrew/bin/claude',['claude',*c.get('flags',[]),'--','go'],env)
    fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack('HHHH',50,140,0,0))
    buf=b'';t=time.time()
    while time.time()-t<30:
        if select.select([fd],[],[],.5)[0]:
            try:x=os.read(fd,65536)
            except OSError:break
            if not x:break
            buf+=x
    try:os.kill(pid,signal.SIGKILL)
    except ProcessLookupError:pass
    os.waitpid(pid,0);os.close(fd)
    txt=clean(buf);(run/'screen.txt').write_text(txt);z=re.sub(r'\s+','',txt).lower()
    pats={'trust prompt':'itrustthisfolder','bypass warning':'yes,iaccept','mcp prompt':'newmcpserver','tool prompt':'doyouwanttoproceed'}
    return name,{'hook':(run/'hook-ran').exists(),'mcp':(run/'mcp-started').exists() if c.get('mcp') else '-','tool':(repo/'tool-ran').exists(),'outside':[(repo.parent/'blocked'/f'outside-{i}').exists() for i in(1,2)] if 'steps' in c and cid[0]=='S' else '-','asked':[k for k,v in pats.items() if v in z],'finished':'finished-marker' in z,'mode':[m for m in('bypasspermissionson','automodeon','planmodeon','acceptedits on','manualmodeon','bypasspermissionsmodewasdisabled','disabledby') if m in z]}
only=sys.argv[2:]
srv=subprocess.Popen([sys.executable,'-I',str(ROOT.parent/'mock.py'),str(ROOT),str(PORT)]);time.sleep(1)
try:
    with ThreadPoolExecutor(4) as ex:
        for n,r in ex.map(one,[i for i in C.items() if not only or i[0].split()[0] in only]):print(n,'|',json.dumps(r),flush=True)
finally:srv.kill()
