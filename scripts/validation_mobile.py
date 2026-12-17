"""Espace de validation distant : seules les productions publiées sont accessibles."""
import json
import os
import secrets
import shutil
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
import creation as c
import projets_montage as pm
import file_missions as queue

MAX=128*1024**2
def root():return c.OUT.parent/"validation-mobile"

@contextmanager
def db():
    root().mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(root()/"review.sqlite3",timeout=15,isolation_level=None)
    con.row_factory=sqlite3.Row
    try:
        con.execute("""CREATE TABLE IF NOT EXISTS reviews(
            id TEXT PRIMARY KEY,kind TEXT NOT NULL,mission TEXT NOT NULL,
            title TEXT NOT NULL,digest TEXT NOT NULL,size INTEGER NOT NULL,
            state TEXT NOT NULL,created REAL NOT NULL,decision REAL)""")
        yield con
    finally:con.close()

def output(kind,key):
    rec=queue.module(kind).read(pm.checked(key))
    if rec["state"] not in ("a_valider","valide"):
        raise ValueError("Production non disponible pour validation.")
    raw=rec["output"] if kind=="creative" else rec["output"]["video"]
    path=Path(raw).resolve(strict=True)
    if not path.is_relative_to(c.OUT.resolve()) or path.suffix.lower()!=".mp4" or not path.is_file():
        raise ValueError("Sortie MP4 non autorisée.")
    if not 0<path.stat().st_size<=MAX:
        raise ValueError("Vidéo limitée à 128 Mio.")
    return path

def publish(kind,key,title,consent):
    if not consent:raise ValueError("Autorisez la consultation distante du film et de son audio.")
    if not isinstance(title,str) or not 1<=len(title.strip())<=100:
        raise ValueError("Titre de 1 à 100 caractères requis.")
    src=output(kind,key);ident=secrets.token_hex(16)
    root().mkdir(parents=True,exist_ok=True);target=root()/(ident+".mp4")
    try:
        with src.open("rb") as inp,target.open("xb") as out:
            shutil.copyfileobj(inp,out);out.flush();os.fsync(out.fileno())
        digest=pm.digest(target)
        if digest!=pm.digest(src):raise ValueError("La production a changé.")
        with db() as con:
            con.execute("INSERT INTO reviews VALUES(?,?,?,?,?,?,'pending',?,NULL)",
                (ident,kind,key,title.strip(),digest,target.stat().st_size,time.time()))
    except BaseException:
        target.unlink(missing_ok=True);raise
    return ident

def items():
    with db() as con:
        return [dict(r) for r in con.execute("SELECT * FROM reviews ORDER BY created DESC LIMIT 100")]

def get(key):
    with db() as con:
        r=con.execute("SELECT * FROM reviews WHERE id=?",(pm.checked(key),)).fetchone()
    if not r or r["state"]=="revoked":raise ValueError("Publication indisponible.")
    return dict(r)

def media(key):
    r=get(key);p=root()/(key+".mp4")
    if p.is_symlink() or not p.is_file() or p.stat().st_size!=r["size"] or pm.digest(p)!=r["digest"]:
        raise ValueError("Vidéo altérée.")
    return r,p

def public_items():
    return [{k:r[k] for k in ("id","title","size","digest","state","created")} for r in items() if r["state"]!="revoked"]

def decide(key,digest,decision):
    if decision not in ("approved","changes"):raise ValueError("Décision inconnue.")
    r,_=media(key)
    if digest!=r["digest"]:raise ValueError("Version différente.")
    with db() as con:
        cur=con.execute("UPDATE reviews SET state=?,decision=? WHERE id=? AND state='pending' AND digest=?",
            (decision,time.time(),key,digest))
        if cur.rowcount!=1:raise ValueError("Décision déjà enregistrée ou publication retirée.")
    return decision

def apply(key,consent):
    if not consent:raise ValueError("Confirmez la validation dans le studio.")
    r,_=media(key)
    if r["state"]!="approved":raise ValueError("Aucune approbation distante.")
    if pm.digest(output(r["kind"],r["mission"]))!=r["digest"]:
        raise ValueError("La production locale ne correspond plus à la version approuvée.")
    mod=queue.module(r["kind"])
    if mod.read(r["mission"])["state"]!="valide":mod.validate(r["mission"])
    return "Validation appliquée à la version locale correspondante."

def revoke(key,confirmed):
    if not confirmed:raise ValueError("Confirmez le retrait.")
    pm.checked(key)
    with db() as con:
        con.execute("UPDATE reviews SET state='revoked' WHERE id=?",(key,))
    (root()/(key+".mp4")).unlink(missing_ok=True)
    return "Publication retirée ; les copies déjà reçues restent hors contrôle."
