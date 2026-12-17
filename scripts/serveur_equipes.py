"""API HTTPS d'équipe : accès individuel, révisions et contrôle de concurrence."""
import argparse
import hashlib
import json
import os
import re
import ssl
import tempfile
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPSHandler
from urllib.error import HTTPError
from serveur_hybride import NoRedirect
import equipes as e
import collaboration as share
import partage_projets as bundles
import projets_montage as pm

ROUTE=re.compile(r"/v1/team/(workspaces(?:/[0-9a-f]{32})?|revisions/[0-9a-f]{32})")

def server(host,port,cert=None,keyfile=None):
    if host!="127.0.0.1" and not (cert and keyfile):
        raise ValueError("HTTPS obligatoire hors boucle locale.")
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup();self.connection.settimeout(30)
        def log_message(self,*args):
            pass
        def reply(self,status,value):
            raw=json.dumps(value,ensure_ascii=False).encode()
            self.send_response(status);self.send_header("Content-Type","application/json")
            self.send_header("Cache-Control","no-store");self.send_header("Content-Length",str(len(raw)))
            self.end_headers();self.wfile.write(raw)
        def member(self):
            try:
                header=self.headers.get("Authorization","")
                if not header.startswith("Bearer "):
                    raise PermissionError()
                return e.auth(header[7:])
            except (PermissionError,ValueError):
                self.reply(401,{"error":"Accès refusé."});return None
        def do_GET(self):
            member=self.member()
            if not member:return
            if not ROUTE.fullmatch(self.path):
                self.reply(404,{"error":"Route inconnue."});return
            try:
                if self.path=="/v1/team/workspaces":
                    self.reply(200,e.workspaces());return
                key=self.path.rsplit("/",1)[1]
                if "/workspaces/" in self.path:
                    self.reply(200,e.history(key));return
                row,file=e.archive(key)
                with file.open("rb") as f:
                    self.send_response(200);self.send_header("Content-Type","application/zip")
                    self.send_header("Content-Length",str(row["size"]))
                    self.send_header("Cache-Control","no-store");self.end_headers()
                    for chunk in iter(lambda:f.read(1024*1024),b""):
                        self.wfile.write(chunk)
            except (OSError,ValueError,KeyError):
                self.close_connection=True
        def do_POST(self):
            member=self.member()
            if not member:return
            if member["role"] not in ("editeur","administrateur"):
                self.reply(403,{"error":"Lecture seule."});return
            if not re.fullmatch(r"/v1/team/workspaces/[0-9a-f]{32}",self.path):
                self.reply(404,{"error":"Route inconnue."});return
            try:
                length=int(self.headers.get("Content-Length","0"))
                parent=self.headers.get("X-Parent-Revision")
                digest=self.headers.get("X-Archive-SHA256","")
                if not 0<length<=e.MAX or parent is None or not re.fullmatch(r"[0-9a-f]{64}",digest):
                    raise ValueError("En-têtes invalides.")
                if parent!="initial":pm.checked(parent)
                with tempfile.TemporaryDirectory() as tmp:
                    file=Path(tmp)/"upload.zip";h=hashlib.sha256();left=length
                    with file.open("xb") as f:
                        while left:
                            chunk=self.rfile.read(min(left,1024*1024))
                            if not chunk:raise ValueError("Transfert incomplet.")
                            f.write(chunk);h.update(chunk);left-=len(chunk)
                    if h.hexdigest()!=digest:raise ValueError("Archive altérée.")
                    row=e.commit(self.path.rsplit("/",1)[1],None if parent=="initial" else parent,member,file)
                self.reply(201,row)
            except e.Conflict as exc:
                self.reply(409,{"error":str(exc),"head":exc.head})
            except PermissionError:
                self.reply(403,{"error":"Publication refusée."})
            except Exception:
                self.reply(400,{"error":"Archive ou requête non conforme."})
    srv=HTTPServer((host,port),Handler)
    if cert and keyfile:
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2
        try:
            ctx.load_cert_chain(cert,keyfile);srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
        except Exception:
            srv.server_close();raise
    return srv

def request(base,secret,route,ca=None,data=None,headers=None):
    share.token(secret);u=urlsplit(base)
    if (not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ("","/")
        or (u.scheme!="https" and not (u.scheme=="http" and u.hostname=="127.0.0.1"))):
        raise ValueError("Adresse HTTPS requise.")
    if not ROUTE.fullmatch(route):
        raise ValueError("Route interdite.")
    ctx=ssl.create_default_context(cafile=ca or None)
    req=Request(base.rstrip("/")+route,data=data,headers={"Authorization":"Bearer "+secret,**(headers or {})})
    return build_opener(ProxyHandler({}),NoRedirect(),HTTPSHandler(context=ctx)).open(req,timeout=90)

def read_json(res):
    raw=res.read(4*1024*1024+1)
    if len(raw)>4*1024*1024:raise ValueError("Réponse trop grande.")
    return json.loads(raw)

def catalogue(base,secret,ca=None):
    with request(base,secret,"/v1/team/workspaces",ca) as res:return read_json(res)

def history(base,secret,key,ca=None):
    with request(base,secret,"/v1/team/workspaces/"+pm.checked(key),ca) as res:return read_json(res)

def publish(base,secret,workspace,parent,version,consent,ca=None):
    if not consent:raise ValueError("Autorisez le partage des médias.")
    pm.checked(workspace)
    if parent is not None:pm.checked(parent)
    manifest,*_=pm.load(version)
    if {n.split(".")[0] for n in bundles.keys(manifest)}&share.private_hashes():
        raise ValueError("Une référence vocale privée originale figure dans le projet.")
    path=Path(bundles.export_bundle(version))
    try:
        if path.stat().st_size>e.MAX:raise ValueError("Archive limitée à 128 Mio.")
        e.verify_zip(path)
        # Stream the archive rather than loading it into RAM.
        with path.open("rb") as f:
            headers={"Content-Type":"application/zip","Content-Length":str(path.stat().st_size),
              "X-Parent-Revision":parent or "initial","X-Archive-SHA256":pm.digest(path)}
            try:
                with request(base,secret,"/v1/team/workspaces/"+workspace,ca,f,headers) as res:return read_json(res)
            except HTTPError as exc:
                if exc.code==409:raise e.Conflict(read_json(exc).get("head")) from None
                raise
    finally:
        path.unlink(missing_ok=True)

def receive(base,secret,workspace,revision,consent,ca=None):
    if not consent:raise ValueError("Confirmez la confiance dans les médias.")
    row=next((r for r in history(base,secret,workspace,ca)["revisions"] if r["id"]==revision),None)
    if not row or type(row["size"]) is not int or not 0<row["size"]<=e.MAX:
        raise ValueError("Révision indisponible.")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"archive.zip";n=0;h=hashlib.sha256()
        with request(base,secret,"/v1/team/revisions/"+pm.checked(revision),ca) as res,path.open("xb") as f:
            for chunk in iter(lambda:res.read(1024*1024),b""):
                n+=len(chunk)
                if n>row["size"]:raise ValueError("Archive excessive.")
                f.write(chunk);h.update(chunk)
        if n!=row["size"] or h.hexdigest()!=row["digest"]:raise ValueError("Archive altérée.")
        return bundles.import_bundle(path)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--host",default="127.0.0.1");p.add_argument("--port",type=int,default=7863)
    p.add_argument("--cert");p.add_argument("--key")
    a=p.parse_args();srv=server(a.host,a.port,a.cert,a.key)
    try:srv.serve_forever()
    finally:srv.server_close()
