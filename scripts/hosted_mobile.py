"""HTTPS-hosted PWA shell; explicit, authenticated relay to a private studio.

The hosting edge must terminate TLS. No local inference, data store, open proxy,
or remote call until an operator configures the fixed upstream and authenticates.
"""
import hmac
import ipaddress
import json
import os
import re
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from mobile_assets import asset

TOKEN=re.compile(r"[A-Za-z0-9_+/=-]{32,128}")
UPSTREAM_TOKEN=re.compile(r"[A-Za-z0-9_-]{32,128}")
VIDEO=re.compile(r"/api/reviews/[a-f0-9]{32}/video")
DECISION=re.compile(r"/api/reviews/[a-f0-9]{32}/decision")
GETS={"/api/options","/api/missions","/api/reviews"}
POSTS={"/api/estimate","/api/missions"}
CSP="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; manifest-src 'self'; worker-src 'self'; media-src blob:; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
MAX_JSON=2*1024*1024
MAX_VIDEO=128*1024*1024

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def upstream_url(value):
    if not value:
        return ""
    u=urlsplit(value)
    if (u.scheme!="https" or not u.hostname or u.username or u.password or
            u.port not in (None,443) or u.path not in ("","/") or u.query or u.fragment or
            not re.fullmatch(r"[A-Za-z0-9.-]+",u.hostname) or "." not in u.hostname):
        raise ValueError("L'amont doit être une origine HTTPS publique, sans chemin.")
    try:
        ipaddress.ip_address(u.hostname)
    except ValueError:
        pass
    else:
        raise ValueError("Un nom DNS HTTPS est exigé.")
    if u.hostname.endswith((".local",".localhost",".internal")):
        raise ValueError("Origine privée non routable.")
    return "https://"+u.hostname

def public_dns(base):
    host=urlsplit(base).hostname
    addresses=socket.getaddrinfo(host,443,type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses):
        raise ValueError("Adresse amont non publique.")

def relay(base, secret, route, method, data):
    public_dns(base)
    request=Request(base+route,data=data,method=method,headers={
        "Authorization":"Bearer "+secret,"Accept-Encoding":"identity",
        "Content-Type":"application/json"})
    return build_opener(ProxyHandler({}),NoRedirect()).open(request,timeout=30)

class BoundedServer(ThreadingHTTPServer):
    # Limit simultaneous sockets, including long video transfers. Overload
    # closes the connection; no unbounded threads or retry loops.
    def __init__(self,*args,**kwargs):
        self.slots=threading.BoundedSemaphore(8)
        super().__init__(*args,**kwargs)
    def process_request(self,request,client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request,client_address)
        except BaseException:
            self.slots.release()
            raise
    def process_request_thread(self,request,client_address):
        try:
            super().process_request_thread(request,client_address)
        finally:
            self.slots.release()

def server(host,port,secret,base="",upstream_secret="",transport=relay):
    if not TOKEN.fullmatch(secret):
        raise ValueError("Jeton passerelle de 32 à 128 caractères requis.")
    base=upstream_url(base)
    if bool(base)!=bool(upstream_secret) or (base and not UPSTREAM_TOKEN.fullmatch(upstream_secret)):
        raise ValueError("Origine et jeton amont doivent être configurés ensemble.")
    if base and hmac.compare_digest(secret,upstream_secret):
        raise ValueError("Utilisez deux jetons distincts.")

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(30)
        def log_message(self,*args):
            pass
        def headers_for(self,status,kind,size):
            self.send_response(status)
            self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(size))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Security-Policy",CSP)
            self.end_headers()
        def reply(self,status,message):
            raw=json.dumps(message,ensure_ascii=False).encode()
            self.headers_for(status,"application/json; charset=utf-8",len(raw))
            self.wfile.write(raw)
        def auth(self):
            if not hmac.compare_digest(self.headers.get("Authorization","").encode(),("Bearer "+secret).encode()):
                self.reply(401,{"error":"Accès refusé."})
                return False
            return True
        def do_GET(self):
            if self.path=="/healthz":
                self.reply(200,{"status":"ok"})
                return
            public=asset(self.path)
            if public:
                raw,kind=public
                self.headers_for(200,kind,len(raw))
                self.wfile.write(raw)
                return
            if not self.auth():
                return
            if self.path=="/api/hosting":
                self.reply(200,{"amont_configure":bool(base),"inference_hebergee":False})
                return
            if self.path not in GETS and not VIDEO.fullmatch(self.path):
                self.reply(404,{"error":"Route inconnue."})
                return
            self.forward("GET")
        def do_POST(self):
            if not self.auth():
                return
            if self.path not in POSTS and not DECISION.fullmatch(self.path):
                self.reply(404,{"error":"Route inconnue."})
                return
            try:
                limit=1024 if DECISION.fullmatch(self.path) else 16000
                if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length",[]))!=1:
                    raise ValueError()
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=limit or self.headers.get_content_type()!="application/json":
                    raise ValueError()
                raw=self.rfile.read(n)
                if len(raw)!=n or not isinstance(json.loads(raw),dict):
                    raise ValueError()
            except (ValueError,OSError):
                self.reply(400,{"error":"Requête invalide."})
                return
            self.forward("POST",raw)
        def forward(self,method,data=None):
            if not base:
                self.reply(503,{"error":"Studio privé non raccordé : aucune opération exécutée."})
                return
            try:
                response=transport(base,upstream_secret,self.path,method,data)
            except HTTPError as exc:
                status=exc.code if exc.code in (400,401,403,404,409,429,503) else 502
                exc.close()
                self.reply(status,{"error":"Opération non confirmée ; vérifiez le suivi avant toute répétition."})
                return
            except (URLError,OSError,ValueError):
                self.reply(502,{"error":"Studio privé inaccessible ; aucune relance automatique."})
                return
            with response:
                video=bool(VIDEO.fullmatch(self.path))
                try:
                    if response.status!=200 or response.headers.get_content_type()!=("video/mp4" if video else "application/json"):
                        raise ValueError()
                    n=int(response.headers.get("Content-Length","0"))
                    if not 0<n<=(MAX_VIDEO if video else MAX_JSON):
                        raise ValueError()
                except (ValueError,AttributeError):
                    self.reply(502,{"error":"Réponse amont invalide."})
                    return
                # JSON is fully validated before sending. Video streams without
                # writing to persistent disk; the PWA checks expected size.
                if not video:
                    try:
                        raw=response.read(n+1)
                        if len(raw)!=n:
                            raise ValueError()
                        json.loads(raw)
                    except (ValueError,OSError):
                        self.reply(502,{"error":"Réponse amont incomplète."})
                        return
                    self.headers_for(200,"application/json; charset=utf-8",n)
                    self.wfile.write(raw)
                else:
                    self.headers_for(200,"video/mp4",n)
                    remaining=n
                    try:
                        while remaining:
                            block=response.read(min(remaining,65536))
                            if not block:
                                break
                            self.wfile.write(block)
                            remaining-=len(block)
                    except OSError:
                        pass
    return BoundedServer((host,port),Handler)

if __name__=="__main__":
    srv=server("0.0.0.0",int(os.getenv("PORT","10000")),
               os.getenv("EBOULE_GATEWAY_TOKEN",""),
               os.getenv("EBOULE_STUDIO_ORIGIN",""),
               os.getenv("EBOULE_STUDIO_UPSTREAM_TOKEN",""))
    try:
        srv.serve_forever()
    finally:
        srv.server_close()
