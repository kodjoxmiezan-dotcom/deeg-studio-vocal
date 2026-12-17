"""Historique collaboratif à révisions immuables et accès individuels.
Serveur de confiance : aucun ZIP distant n'est extrait ni exécuté ici.
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from zipfile import ZipFile
import projets_montage as pm
import partage_projets as bundles
import collaboration as sharing

MAX=128*1024*1024
ROLES={"lecteur","editeur","administrateur"}

def root():
    return pm.root()/"equipes"

@contextmanager
def db():
    root().mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(root()/"equipe.sqlite3",timeout=20,isolation_level=None)
    con.row_factory=sqlite3.Row
    try:
        con.execute("PRAGMA foreign_keys=ON")
        con.executescript("""
        CREATE TABLE IF NOT EXISTS members(id TEXT PRIMARY KEY,name TEXT NOT NULL,
          role TEXT NOT NULL,token_hash TEXT NOT NULL UNIQUE,active INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS workspaces(id TEXT PRIMARY KEY,title TEXT NOT NULL,head TEXT);
        CREATE TABLE IF NOT EXISTS revisions(id TEXT PRIMARY KEY,workspace TEXT NOT NULL
          REFERENCES workspaces(id),parent TEXT,author TEXT NOT NULL REFERENCES members(id),
          digest TEXT NOT NULL,size INTEGER NOT NULL,created REAL NOT NULL);
        """)
        yield con
    finally:
        con.close()

def name(value):
    if not isinstance(value,str) or not 1<=len(value.strip())<=100:
        raise ValueError("Nom de 1 à 100 caractères requis.")
    return value.strip()

def add_member(label,role):
    # Local administrator only; no remote endpoint for granting permissions.
    if role not in ROLES:
        raise ValueError("Rôle inconnu.")
    key=secrets.token_hex(16);secret=sharing.new_token()
    with db() as con:
        con.execute("INSERT INTO members VALUES(?,?,?,?,1)",(key,name(label),role,
            hashlib.sha256(secret.encode()).hexdigest()))
    return {"id":key,"nom":label,"role":role,"jeton":secret}

def members():
    with db() as con:
        return [dict(x) for x in con.execute("SELECT id,name,role,active FROM members ORDER BY name")]

def revoke_member(key):
    with db() as con:
        con.execute("UPDATE members SET active=0 WHERE id=?",(pm.checked(key),))

def auth(secret):
    secret=sharing.token(secret)
    digest=hashlib.sha256(secret.encode()).hexdigest()
    with db() as con:
        member=con.execute("SELECT id,name,role FROM members WHERE token_hash=? AND active=1",(digest,)).fetchone()
    if not member:
        raise PermissionError("Accès refusé.")
    return dict(member)

def create_workspace(title):
    key=secrets.token_hex(16)
    with db() as con:
        con.execute("INSERT INTO workspaces VALUES(?,?,NULL)",(key,name(title)))
    return key

def workspaces():
    with db() as con:
        return [dict(x) for x in con.execute("SELECT * FROM workspaces ORDER BY title,id")]

def history(key):
    key=pm.checked(key)
    with db() as con:
        ws=con.execute("SELECT * FROM workspaces WHERE id=?",(key,)).fetchone()
        if not ws:
            raise ValueError("Espace inconnu.")
        rows=con.execute("SELECT r.*,m.name AS author_name FROM revisions r JOIN members m ON r.author=m.id WHERE workspace=? ORDER BY created DESC,id DESC",(key,)).fetchall()
    return {"workspace":dict(ws),"revisions":[dict(x) for x in rows]}

def archive(key):
    key=pm.checked(key)
    with db() as con:
        row=con.execute("SELECT * FROM revisions WHERE id=?",(key,)).fetchone()
    if not row:
        raise ValueError("Révision inconnue.")
    file=root()/"archives"/(key+".zip")
    if file.is_symlink() or not file.is_file() or file.stat().st_size!=row["size"] or pm.digest(file)!=row["digest"]:
        raise ValueError("Archive altérée.")
    return dict(row),file

def verify_zip(path):
    # Bound compressed and expanded data; no extraction, no FFmpeg on the server.
    if not 0<Path(path).stat().st_size<=MAX:
        raise ValueError("Archive limitée à 128 Mio.")
    with ZipFile(path) as z:
        entries=z.infolist()
        if len(entries)>304 or len({x.filename for x in entries})!=len(entries) or sum(x.file_size for x in entries)>MAX:
            raise ValueError("Archive non conforme.")
        info=z.getinfo("projet.json")
        if info.file_size>bundles.MANIFEST:
            raise ValueError("Manifeste trop grand.")
        manifest=json.loads(z.read(info))
        names=bundles.keys(manifest)
        if set(z.namelist())!={"projet.json"}|{"medias/"+n for n in names}:
            raise ValueError("Entrées inattendues.")
        if {n.split(".")[0] for n in names}&sharing.private_hashes():
            raise ValueError("Une référence vocale privée originale est présente.")
        for n in names:
            h=hashlib.sha256()
            with z.open("medias/"+n) as f:
                for chunk in iter(lambda:f.read(1024*1024),b""):
                    h.update(chunk)
            if not hmac.compare_digest(h.hexdigest(),n.split(".")[0]):
                raise ValueError("Média altéré.")
    return manifest

class Conflict(ValueError):
    def __init__(self,head):
        super().__init__("Une nouvelle version a été publiée depuis votre dernière synchronisation.")
        self.head=head

def commit(workspace,parent,member,path):
    workspace=pm.checked(workspace)
    if parent is not None:
        pm.checked(parent)
    if member["role"] not in ("editeur","administrateur"):
        raise PermissionError("Ce membre ne peut pas publier.")
    verify_zip(path)
    key=secrets.token_hex(16);folder=root()/"archives";folder.mkdir(parents=True,exist_ok=True)
    target=folder/(key+".zip")
    digest=pm.digest(path);size=Path(path).stat().st_size
    with db() as con:
        con.execute("BEGIN IMMEDIATE")
        try:
            current=con.execute("SELECT head FROM workspaces WHERE id=?",(workspace,)).fetchone()
            active=con.execute("SELECT role FROM members WHERE id=? AND active=1",(member["id"],)).fetchone()
            if not active or active["role"] not in ("editeur","administrateur"):
                raise PermissionError("Publication non autorisée.")
            if not current:
                raise ValueError("Espace inconnu.")
            if current["head"]!=parent:
                raise Conflict(current["head"])
            # Copy rather than moving caller's local project.
            import shutil
            with target.open("xb") as f,Path(path).open("rb") as src:
                shutil.copyfileobj(src,f);f.flush();os.fsync(f.fileno())
            con.execute("INSERT INTO revisions VALUES(?,?,?,?,?,?,?)",
                        (key,workspace,parent,member["id"],digest,size,time.time()))
            con.execute("UPDATE workspaces SET head=? WHERE id=?",(key,workspace))
            con.commit()
        except BaseException:
            con.rollback();target.unlink(missing_ok=True);raise
    return {"id":key,"workspace":workspace,"parent":parent,"digest":digest,"size":size}
