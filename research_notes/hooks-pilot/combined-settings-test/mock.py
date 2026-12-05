import json,sys,pathlib,threading
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=pathlib.Path(sys.argv[1]);lock=threading.Lock()
class H(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a):pass
    def send(s,b,t='application/json'):
        s.send_response(200);s.send_header('content-type',t);s.send_header('content-length',str(len(b)));s.end_headers();s.wfile.write(b)
    def do_HEAD(s):s.send(b'')
    def do_GET(s):s.send(b'{}')
    def do_POST(s):
        d=json.loads(s.rfile.read(int(s.headers.get('content-length',0))) or b'{}')
        case=s.path.split('/')[1];run=root/case
        if 'count_tokens' in s.path:return s.send(b'{"input_tokens":10}')
        if '/messages' not in s.path:return s.send(b'{}')
        tools=[t.get('name') for t in d.get('tools',[])]
        res=[b for m in d['messages'] if isinstance(m['content'],list) for b in m['content'] if b.get('type')=='tool_result']
        steps=json.loads((run/'steps.json').read_text())
        with lock,open(run/'api.log','a') as f:f.write(json.dumps({'bash':'Bash' in tools,'n':len(res),'last':str(res[-1].get('content'))[:500] if res else None})+'\n')
        use='Bash' in tools and len(res)<len(steps)
        block={'type':'tool_use','id':f'toolu_{case}_{len(res)}','name':'Bash','input':{}} if use else {'type':'text','text':''}
        delta={'type':'input_json_delta','partial_json':json.dumps(steps[len(res)])} if use else {'type':'text_delta','text':'finished-marker'}
        stop='tool_use' if use else 'end_turn'
        base={'id':'msg_x','type':'message','role':'assistant','model':d.get('model'),'usage':{'input_tokens':1,'output_tokens':1},'stop_sequence':None}
        if not d.get('stream'):
            return s.send(json.dumps({**base,'stop_reason':stop,'content':[{**block,'input':steps[len(res)]} if use else {'type':'text','text':'ok'}]}).encode())
        ev=[{'type':'message_start','message':{**base,'content':[],'stop_reason':None}},{'type':'content_block_start','index':0,'content_block':block},{'type':'content_block_delta','index':0,'delta':delta},{'type':'content_block_stop','index':0},{'type':'message_delta','delta':{'stop_reason':stop,'stop_sequence':None},'usage':{'output_tokens':1}},{'type':'message_stop'}]
        s.send(''.join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in ev).encode(),'text/event-stream')
ThreadingHTTPServer(('127.0.0.1',int(sys.argv[2])),H).serve_forever()
