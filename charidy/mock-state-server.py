# שרת מצב מקומי לבדיקות בלבד. מריצים אותו לפני suite.py:
#   python3 mock-state-server.py
# הוא מממש את אותו חוזה כמו שירות המצב האמיתי, כדי שאפשר יהיה
# להריץ את חבילת הבדיקות בלי תלות בסביבה חיצונית.
import json, http.server, socketserver
STATE = {'approved': [], 'offline': [], 'confetti': False, 'manual': True, 'updatedAt': 0}
LOGS = []
SEATS = []
LIMIT = 250
PW = 'test-password'
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _h(self, code=200):
        self.send_response(code)
        self.send_header('Access-Control-Allow-Origin','*')
        self.send_header('Access-Control-Allow-Methods','GET,POST,OPTIONS')
        self.send_header('Access-Control-Allow-Headers','Content-Type,X-BHG-Key')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.end_headers()
    def do_OPTIONS(self): self._h(); self.wfile.write(b'')
    def do_GET(self):
        if 'join=' in self.path:
            import urllib.parse as up
            q = up.parse_qs(up.urlparse(self.path).query); i = q.get('join',[''])[0]
            if i in SEATS: r = {'ok':True,'n':len(SEATS),'limit':LIMIT}
            elif len(SEATS) >= LIMIT: r = {'ok':False,'full':True,'n':len(SEATS),'limit':LIMIT}
            else: SEATS.append(i); r = {'ok':True,'n':len(SEATS),'limit':LIMIT}
            self._h(); self.wfile.write(json.dumps(r).encode()); return
        if 'seats' in self.path: self._h(); self.wfile.write(json.dumps({'n':len(SEATS),'limit':LIMIT}).encode()); return
        if 'logs' in self.path: self._h(); self.wfile.write(json.dumps(LOGS).encode()); return
        if 'ping' in self.path: self._h(); self.wfile.write(b'{"ok":true}'); return
        self._h(); self.wfile.write(json.dumps(STATE).encode())
    def do_POST(self):
        global STATE, LOGS
        n0 = int(self.headers.get('Content-Length',0))
        raw = self.rfile.read(n0) or b'{}'
        pre = json.loads(raw)
        if isinstance(pre.get('log'), list):
            LOGS = (LOGS + pre['log'][:20])[-200:]
            self._h(); self.wfile.write(json.dumps({'ok':True,'kept':len(LOGS)}).encode()); return
        if pre.get('reset'):
            if pre['reset'] in ('seats','all'): SEATS.clear()
            if pre['reset'] in ('logs','all'): LOGS.clear()
            self._h(); self.wfile.write(json.dumps({'ok':True}).encode()); return
        if self.headers.get('X-BHG-Key','') != PW:
            self._h(401); self.wfile.write(b'{"error":"unauthorized"}'); return
        b = pre
        STATE = {'approved':[str(x) for x in b.get('approved',[])], 'offline':b.get('offline',[]),
                 'confetti':bool(b.get('confetti')), 'manual':b.get('manual',True), 'updatedAt':b.get('updatedAt',0)}
        self._h(); self.wfile.write(json.dumps(STATE).encode())
socketserver.TCPServer.allow_reuse_address = True
socketserver.TCPServer(('127.0.0.1', 8766), H).serve_forever()
