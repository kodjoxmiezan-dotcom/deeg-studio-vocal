"""Client Web mobile, accès par jeton, TLS obligatoire hors boucle locale."""
import argparse
import hmac
import json
import os
import re
import ssl
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
import validation_mobile as v
import pilotage_mobile as pilot
import collaboration as share

PAGE=Path(__file__).with_name("client_mobile.html")
def icon(size):
    # Neutral provisional icon; no external assets or private logo.
    import io
    from PIL import Image,ImageDraw
    im=Image.new("RGB",(size,size),"#123b3b")
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((size*.18,size*.18,size*.82,size*.82),radius=size*.12,fill="#216d5f")
    for i,h in enumerate((.18,.36,.52,.30,.16)):
        x=size*(.3+i*.09)
        d.rounded_rectangle((x,size*(.5-h/2),x+size*.05,size*(.5+h/2)),radius=size*.02,fill="#e7c18b")
    b=io.BytesIO();im.save(b,format="PNG");return b.getvalue()


def server(host,port,secret,cert=None,keyfile=None):
    secret=share.token(secret)
    if host!="127.0.0.1" and not (cert and keyfile):
        raise ValueError("HTTPS obligatoire hors boucle locale.")
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup();self.connection.settimeout(30)
        def log_message(self,*args):pass
        def headers_for(self,status,kind,size):
            self.send_response(status)
            self.send_header("Content-Type",kind)
            self.send_header("Content-Length",str(size))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; manifest-src 'self'; worker-src 'self'; media-src blob:; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.end_headers()
        def reply(self,status,data):
            raw=json.dumps(data,ensure_ascii=False).encode()
            self.headers_for(status,"application/json; charset=utf-8",len(raw));self.wfile.write(raw)
        def auth(self):
            if not hmac.compare_digest(self.headers.get("Authorization","").encode(),("Bearer "+secret).encode()):
                self.reply(401,{"error":"Accès refusé."});return False
            return True
        def do_GET(self):
            static={"/manifest.webmanifest":("mobile.webmanifest","application/manifest+json"),
                    "/mobile-sw.js":("mobile-sw.js","application/javascript")}
            if self.path in static:
                filename,kind=static[self.path];data=PAGE.with_name(filename).read_bytes()
                self.headers_for(200,kind,len(data));self.wfile.write(data);return
            if self.path in ("/icon-192.png","/icon-512.png"):
                data=icon(192 if self.path=="/icon-192.png" else 512)
                self.headers_for(200,"image/png",len(data));self.wfile.write(data);return
            if self.path=="/":
                data=PAGE.read_bytes()
                self.headers_for(200,"text/html; charset=utf-8",len(data));self.wfile.write(data);return
            if not self.auth():return
            if self.path=="/api/options":
                self.reply(200,pilot.options());return
            if self.path=="/api/missions":
                self.reply(200,pilot.listing());return
            if self.path=="/api/reviews":
                self.reply(200,v.public_items());return
            match=re.fullmatch(r"/api/reviews/([a-f0-9]{32})/video",self.path)
            if not match:self.reply(404,{"error":"Route inconnue."});return
            try:
                row,path=v.media(match.group(1));f=path.open("rb")
            except (ValueError,OSError,KeyError):
                self.reply(404,{"error":"Vidéo indisponible."});return
            with f:
                self.headers_for(200,"video/mp4",row["size"])
                try:
                    for chunk in iter(lambda:f.read(1024*1024),b""):self.wfile.write(chunk)
                except OSError:pass
        def do_POST(self):
            if not self.auth():return
            if self.path in ("/api/missions","/api/estimate"):
                try:
                    n=int(self.headers.get("Content-Length","0"))
                    if not 0<n<=16000:raise ValueError()
                    x=json.loads(self.rfile.read(n))
                    result=pilot.submit(x) if self.path=="/api/missions" else pilot.estimate(x)
                    self.reply(200,result)
                except (ValueError,OSError,TypeError,KeyError):
                    self.reply(400,{"error":"Demande refusée ou non confirmée. Vérifiez le suivi avant toute nouvelle demande."})
                return
            match=re.fullmatch(r"/api/reviews/([a-f0-9]{32})/decision",self.path)
            if not match:self.reply(404,{"error":"Route inconnue."});return
            try:
                n=int(self.headers.get("Content-Length","0"))
                if not 0<n<=1024:raise ValueError()
                x=json.loads(self.rfile.read(n))
                if set(x)!={"digest","decision"}:raise ValueError()
                result=v.decide(match.group(1),x["digest"],x["decision"])
                self.reply(200,{"state":result})
            except (OSError,ValueError,TypeError,KeyError):
                self.reply(409,{"error":"Décision non enregistrée : vérifiez la version."})
    srv=HTTPServer((host,port),Handler)
    if cert and keyfile:
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2
        try:
            ctx.load_cert_chain(cert,keyfile);srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
        except BaseException:srv.server_close();raise
    return srv

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--host",default="127.0.0.1");p.add_argument("--port",type=int,default=7864)
    p.add_argument("--cert");p.add_argument("--key")
    a=p.parse_args();srv=server(a.host,a.port,os.getenv("EBOULE_REVIEW_TOKEN",""),a.cert,a.key)
    try:srv.serve_forever()
    finally:srv.server_close()
