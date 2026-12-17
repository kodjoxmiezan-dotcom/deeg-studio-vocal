"""Partage explicite de versions de montage, lecture seule sur HTTPS.
Ne sert jamais directement un dossier local ou les références vocales.
"""
import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import ssl
import tempfile
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPSHandler
from serveur_hybride import NoRedirect
import projets_montage as pm
import partage_projets as bundles
import comfy_studio as storage

MAX=bundles.LIMIT+1024*1024
ID=re.compile(r"[0-9a-f]{32}")
TOKEN=re.compile(r"[A-Za-z0-9_-]{32,128}")

def root():
    return pm.root()/"partages-reseau"

def token(value):
    if not isinstance(value,str) or not TOKEN.fullmatch(value):
        raise ValueError("Jeton privé de 32 à 128 caractères requis.")
    return value

def new_token():
    return secrets.token_urlsafe(32)

def checked(key):
    if not isinstance(key,str) or not ID.fullmatch(key):
        raise ValueError("Identifiant de partage invalide.")
    return key

def entry(key):
    key=checked(key)
    path=root()/(key+".json")
    if path.is_symlink():
        raise ValueError("Partage non autorisé.")
    meta=json.loads(path.read_text(encoding="utf8"))
    file=root()/(key+".zip")
    if meta.get("id")!=key or file.is_symlink() or not file.is_file() or file.stat().st_size!=meta["size"]:
        raise ValueError("Partage absent ou altéré.")
    return meta,file

def private_hashes():
    folder=pm.c.OUT.parent/".voix-privees"
    return {pm.digest(p) for p in folder.rglob("*") if p.is_file() and not p.is_symlink()
            and p.suffix.lower() in (".wav",".m4a",".mp3",".flac",".ogg",".mp4",".webm",".aac")}

def publish(version,consent):
    if not consent:
        raise ValueError("Autorisez explicitement le partage de tous les médias du projet.")
    manifest,*_=pm.load(version)
    names=bundles.keys(manifest)
    if {x.split(".")[0] for x in names}&private_hashes():
        raise ValueError("Une référence vocale privée originale figure dans ce montage.")
    folder=root();folder.mkdir(parents=True,exist_ok=True)
    key=secrets.token_hex(16)
    archive=Path(bundles.export_bundle(version))
    target=folder/(key+".zip")
    try:
        if archive.stat().st_size>MAX:
            raise ValueError("Archive trop volumineuse.")
        os.replace(archive,target)
        meta={"id":key,"title":manifest["title"],"size":target.stat().st_size,
              "sha256":pm.digest(target),"published":time.time()}
        storage.write_json(folder/(key+".json"),meta)
        return meta
    except Exception:
        target.unlink(missing_ok=True)
        raise
    finally:
        archive.unlink(missing_ok=True)

def catalogue():
    result=[]
    for p in root().glob("*.json"):
        if ID.fullmatch(p.stem):
            try:
                meta,_=entry(p.stem)
                result.append({k:meta[k] for k in ("id","title","size","sha256","published")})
            except (OSError,ValueError,KeyError,TypeError):
                continue
    return sorted(result,key=lambda x:x["published"],reverse=True)[:200]

def revoke(key,consent):
    if not consent:
        raise ValueError("Confirmez le retrait du partage.")
    key=checked(key)
    (root()/(key+".json")).unlink(missing_ok=True)
    (root()/(key+".zip")).unlink(missing_ok=True)
    return "Partage retiré. Les copies déjà reçues ne sont pas supprimées."

def server(host,port,secret,cert=None,keyfile=None):
    secret=token(secret)
    if host not in ("127.0.0.1","::1") and not (cert and keyfile):
        raise ValueError("HTTPS obligatoire hors boucle locale.")
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(30)
        def log_message(self,*args):
            pass
        def do_GET(self):
            if not hmac.compare_digest(self.headers.get("Authorization","").encode(),("Bearer "+secret).encode()):
                self.send_error(401);return
            if self.path=="/v1/projects":
                raw=json.dumps(catalogue(),ensure_ascii=False).encode("utf8")
                self.send_response(200)
                self.send_header("Content-Type","application/json")
                self.send_header("Cache-Control","no-store")
                self.send_header("Content-Length",str(len(raw)))
                self.end_headers()
                self.wfile.write(raw);return
            match=re.fullmatch(r"/v1/projects/([0-9a-f]{32})",self.path)
            if not match:
                self.send_error(404);return
            try:
                meta,file=entry(match.group(1))
                if pm.digest(file)!=meta["sha256"]:
                    raise ValueError("Archive altérée.")
                src=file.open("rb")
            except (OSError,ValueError,KeyError,TypeError):
                self.send_error(404);return
            with src:
                self.send_response(200)
                self.send_header("Content-Type","application/zip")
                self.send_header("Cache-Control","no-store")
                self.send_header("Content-Length",str(meta["size"]))
                self.end_headers()
                for chunk in iter(lambda:src.read(1024*1024),b""):
                    try:self.wfile.write(chunk)
                    except (OSError,TimeoutError):break
    srv=HTTPServer((host,port),Handler)
    if cert and keyfile:
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version=ssl.TLSVersion.TLSv1_2
        try:
            ctx.load_cert_chain(cert,keyfile)
            srv.socket=ctx.wrap_socket(srv.socket,server_side=True)
        except Exception:
            srv.server_close();raise
    return srv

def connect(base,secret,route,ca=None):
    secret=token(secret)
    u=urlsplit(base)
    if (u.username or u.password or u.query or u.fragment or u.path not in ("","/")
        or not u.hostname or (u.scheme!="https" and not (u.scheme=="http" and u.hostname=="127.0.0.1"))):
        raise ValueError("Adresse HTTPS requise, sauf test sur 127.0.0.1.")
    if not re.fullmatch(r"/v1/projects(?:/[0-9a-f]{32})?",route):
        raise ValueError("Route non autorisée.")
    ctx=ssl.create_default_context(cafile=ca or None)
    req=Request(base.rstrip("/")+route,headers={"Authorization":"Bearer "+secret})
    return build_opener(ProxyHandler({}),NoRedirect(),HTTPSHandler(context=ctx)).open(req,timeout=60)

def remote_catalogue(base,secret,ca=None):
    with connect(base,secret,"/v1/projects",ca) as res:
        raw=res.read(1024*1024+1)
    if len(raw)>1024*1024:
        raise ValueError("Catalogue distant trop grand.")
    rows=json.loads(raw)
    if not isinstance(rows,list) or len(rows)>200:
        raise ValueError("Catalogue invalide.")
    for row in rows:
        checked(row["id"])
        if (type(row["size"]) is not int or not 0<row["size"]<=MAX
            or not re.fullmatch(r"[0-9a-f]{64}",row["sha256"])):
            raise ValueError("Archive distante invalide.")
    return rows

def receive(base,secret,key,consent,ca=None):
    if not consent:
        raise ValueError("Confirmez la confiance dans ce serveur et les médias partagés.")
    key=checked(key)
    row=next((x for x in remote_catalogue(base,secret,ca) if x["id"]==key),None)
    if not row:
        raise ValueError("Partage indisponible.")
    with tempfile.TemporaryDirectory(prefix="eboule-reception-") as tmp:
        path=Path(tmp)/"project.zip";h=hashlib.sha256();n=0
        with connect(base,secret,"/v1/projects/"+key,ca) as res,path.open("xb") as out:
            for chunk in iter(lambda:res.read(1024*1024),b""):
                n+=len(chunk)
                if n>row["size"]:
                    raise ValueError("Taille distante non conforme.")
                h.update(chunk);out.write(chunk)
        if n!=row["size"] or h.hexdigest()!=row["sha256"]:
            raise ValueError("Archive distante altérée.")
        return bundles.import_bundle(path)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--host",default="127.0.0.1")
    parser.add_argument("--port",type=int,default=7862)
    parser.add_argument("--cert")
    parser.add_argument("--key")
    a=parser.parse_args()
    srv=server(a.host,a.port,os.environ.get("EBOULE_SHARE_TOKEN",""),a.cert,a.key)
    try:srv.serve_forever()
    finally:srv.server_close()
