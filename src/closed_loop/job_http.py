"""Loopback-only HTTP adapter over JobCommands; no automatic research or hosting.

The owner injects the existing job service and retains responsibility for CLI
approval, preset limits, shutdown and actual worker drain. Session token is an
in-memory request nonce, not remote authentication or a credential store.
"""
import hmac
import json
import secrets
import socket
import threading
import select
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .job_console import _pairs
from .job_browser import page,JS,CSS

MAX_BODY=16384

class ResearchHTTPServer(ThreadingHTTPServer):
    daemon_threads=False
    block_on_close=True
    allow_reuse_address=False

    def __init__(self,commands,port=0):
        if type(port) is not int or not 0<=port<=65535:raise ValueError('bounded local port required')
        self._connections=set();self._connection_lock=threading.Lock();self._stopping=threading.Event()
        self.commands=commands
        self.session_token=secrets.token_urlsafe(32)
        super().__init__(('127.0.0.1',port),ResearchHTTPHandler)
        self.origin='http://127.0.0.1:'+str(self.server_address[1])
        self.expected_host='127.0.0.1:'+str(self.server_address[1])

    def get_request(self):
        connection,address=super().get_request()
        with self._connection_lock:self._connections.add(connection)
        return connection,address

    def close_request(self,request):
        with self._connection_lock:self._connections.discard(request)
        super().close_request(request)

    def server_close(self):
        # Stop accepting first (serve_forever exit/shutdown), then actively
        # close accepted sockets so partial/slow requests cannot hold shutdown.
        self._stopping.set()
        with self._connection_lock:connections=list(self._connections)
        for connection in connections:
            try:connection.shutdown(socket.SHUT_RDWR)
            except OSError:pass
            connection.close()
        super().server_close()

class ResearchHTTPHandler(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.0'
    rbufsize=0  # body reads below must not lose bytes to an internal prefetch
    server_version='LocalResearch'
    sys_version=''

    def setup(self):
        super().setup()
        self.connection.settimeout(3)

    def handle(self):
        try:super().handle()
        except OSError:pass  # peer disconnect or owner shutdown, not a research retry

    def read_body(self,size):
        self.body_read=True;deadline=time.monotonic()+3;body=bytearray()
        while len(body)<size:
            if self.server._stopping.is_set():raise ConnectionAbortedError('owner shutdown')
            remaining=deadline-time.monotonic()
            if remaining<=0:raise TimeoutError('bounded body deadline')
            try:ready,_,_=select.select([self.connection],[],[],min(.1,remaining))
            except (OSError,ValueError):raise ConnectionAbortedError('transport closed') from None
            if not ready:continue
            chunk=self.connection.recv(size-len(body))
            if not chunk:raise ConnectionAbortedError('incomplete body')
            body.extend(chunk)
        return bytes(body)

    def log_message(self,*args):pass  # no bodies, tokens or private reports in access logs

    def reply(self,status,payload):
        return self.reply_bytes(status,json.dumps(payload,ensure_ascii=True,allow_nan=False).encode(),'application/json; charset=utf-8')

    def reply_bytes(self,status,raw,content_type):
        # Drain a bounded declared body before closing on early rejection.
        # Otherwise Windows can reset the connection before the JSON error is
        # delivered when an OPTIONS/GET/forbidden POST carried a small body.
        if not getattr(self,'body_read',False):
            lengths=self.headers.get_all('Content-Length',[])
            if (len(lengths)==1 and len(lengths[0])<=5 and lengths[0].isascii() and lengths[0].isdigit() and
                0<int(lengths[0])<=MAX_BODY and self.headers.get('Transfer-Encoding') is None):
                try:self.read_body(int(lengths[0]))
                except OSError:pass
            self.body_read=True
        self.close_connection=True
        self.send_response(status)
        self.send_header('Content-Type',content_type)
        self.send_header('Content-Length',str(len(raw)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(raw)

    def local_request(self):
        # Exact host blocks rebinding/foreign Host access to a loopback listener.
        return self.headers.get_all('Host',[])==[self.server.expected_host]

    def do_GET(self):
        if not self.local_request():self.reply(403,dict(ok=False,error='LOCAL_HOST_REQUIRED'));return
        if self.path=='/':self.reply_bytes(200,page(self.server.session_token),'text/html; charset=utf-8');return
        if self.path=='/assets/research.js':self.reply_bytes(200,JS.encode('utf-8'),'text/javascript; charset=utf-8');return
        if self.path=='/assets/research.css':self.reply_bytes(200,CSS.encode('utf-8'),'text/css; charset=utf-8');return
        if self.path!='/health':self.reply(404,dict(ok=False,error='NOT_FOUND'));return
        self.reply(200,dict(ok=True,status='LOCAL_TRANSPORT_ONLY',quality_gate_passed=False))

    def do_POST(self):
        if not self.local_request():self.reply(403,dict(ok=False,error='LOCAL_HOST_REQUIRED'));return
        if self.path!='/api/jobs':self.reply(404,dict(ok=False,error='NOT_FOUND'));return
        if self.headers.get_all('Origin',[])!=[self.server.origin]:self.reply(403,dict(ok=False,error='SAME_ORIGIN_REQUIRED'));return
        tokens=self.headers.get_all('X-Research-Token',[])
        if len(tokens)!=1 or not hmac.compare_digest(tokens[0].encode('utf-8'),self.server.session_token.encode('ascii')):self.reply(403,dict(ok=False,error='SESSION_TOKEN_REQUIRED'));return
        if self.headers.get_all('Content-Type',[])!=['application/json'] or self.headers.get('Transfer-Encoding') is not None:
            self.reply(400,dict(ok=False,error='JSON_LENGTH_REQUIRED'));return
        lengths=self.headers.get_all('Content-Length',[])
        if len(lengths)!=1 or not (len(lengths[0])<=5 and lengths[0].isascii() and lengths[0].isdigit()) or not 0<int(lengths[0])<=MAX_BODY:
            self.reply(413,dict(ok=False,error='BOUNDED_LENGTH_REQUIRED'));return
        try:
            size=int(lengths[0]);raw=self.read_body(size)
            if len(raw)!=size:raise ValueError('incomplete body')
            request=json.loads(raw.decode('utf-8'),object_pairs_hook=_pairs,
                parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite')))
        except (ValueError,UnicodeError,RecursionError,OSError):
            self.reply(400,dict(ok=False,error='INVALID_JSON'));return
        result=self.server.commands.handle(request)
        self.reply(200 if result.get('ok') is True else 400,result)

    def do_OPTIONS(self):self.reply(405,dict(ok=False,error='METHOD_NOT_ALLOWED'))
