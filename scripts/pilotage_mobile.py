"""Mobile mission submissions, restricted to locally approved presets.
Persist the submission before creating a job. Never replay an uncertain request.
"""
import json
import os
import hashlib
import sqlite3
import time
from pathlib import Path
from contextlib import contextmanager
import creation as c
import missions_creatives as creative
import file_missions as queue
import projets_montage as pm
import validation_mobile as review

def presets():
    path=os.environ.get("EBOULE_MOBILE_PRESETS","")
    if not path:return {}
    f=Path(path)
    if f.stat().st_size>65536:raise ValueError("Configuration trop grande.")
    x=json.loads(f.read_text(encoding="utf8"))
    if not isinstance(x,dict) or len(x)>12:raise ValueError("Configuration de presets invalide.")
    for k,p in x.items():
        if not isinstance(k,str) or not 1<=len(k)<=60 or not isinstance(p,dict):
            raise ValueError("Preset invalide.")
        required={"model","image","music","video","chant","personal_voice"}
        if not required<=set(p) or set(p)-required-{"critic_model","auto_repair"}:
            raise ValueError("Champs du preset invalides.")
        if not all(isinstance(p[a],str) for a in ("model","image","music","video")) or any(type(p[a]) is not bool for a in ("chant","personal_voice")):
            raise ValueError("Types du preset invalides.")
        p.setdefault("critic_model","");p.setdefault("auto_repair",False)
        if not isinstance(p["critic_model"],str) or type(p["auto_repair"]) is not bool:
            raise ValueError("Options de qualification invalides.")
        if p["auto_repair"] and (not p["critic_model"] or not p["video"]):
            raise ValueError("Correction : modèle critique et animation locale requis.")
        if p["image"]=="Pool GPU privé":
            raise ValueError("Les missions mobiles sont limitées aux moteurs locaux approuvés.")
    return x

@contextmanager
def db():
    folder=c.OUT.parent/"pilotage-mobile";folder.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(folder/"requests.sqlite3",timeout=15,isolation_level=None);con.row_factory=sqlite3.Row
    try:
        con.execute("""CREATE TABLE IF NOT EXISTS requests(
          id TEXT PRIMARY KEY,digest TEXT NOT NULL,title TEXT NOT NULL,
          state TEXT NOT NULL,mission TEXT,created REAL NOT NULL,estimate TEXT NOT NULL)""")
        yield con
    finally:con.close()

def options():
    config=presets()
    return {"presets":list(config),"quality":{k:{"review":bool(p["critic_model"]),"max_corrections":2 if p["auto_repair"] else 0} for k,p in config.items()},"strategies":list(creative.STRATEGIES),
            "min_duration":5,"max_duration":120,
            "note":"Presets autorisés par l'administrateur local ; aucune API commerciale."}

def parameters(data):
    if not isinstance(data,dict) or set(data)!={"id","preset","brief","strategy","duration","consent","revision"}:
        raise ValueError("Requête invalide.")
    key=pm.checked(data["id"])
    if data["consent"] is not True:raise ValueError("Autorisation requise.")
    p=presets().get(data["preset"])
    if not p:raise ValueError("Preset non autorisé.")
    brief=data["brief"]
    if not isinstance(brief,str) or not 1<=len(brief.strip())<=2000:raise ValueError("Mission de 1 à 2000 caractères.")
    if type(data["duration"]) is not int:raise ValueError("Durée entière requise.")
    creative.count_scenes(data["strategy"],data["duration"])
    if data["revision"]:
        r,_=review.media(data["revision"])
        if r["state"]!="changes" or r["kind"]!="creative":
            raise ValueError("Seul un clip avec corrections demandées peut être révisé.")
        original=creative.read(r["mission"])
        brief=("Mission initiale : "+original["brief"][:2500]+"\nCorrections demandées : "+brief.strip())[:5000]
    return key,p,brief

def estimate(data):
    _,p,_=parameters(data)
    return creative.estimate(data["strategy"],data["duration"],p["image"],p["music"],p["video"],p["model"],p["chant"],p["personal_voice"],None,p["critic_model"],p["auto_repair"])

def submit(data):
    if not isinstance(data,dict) or "id" not in data:raise ValueError("Demande invalide.")
    key=pm.checked(data["id"])
    digest=hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    with db() as con:
        existing=con.execute("SELECT * FROM requests WHERE id=?",(key,)).fetchone()
        if existing:
            if existing["digest"]!=digest:raise ValueError("Identifiant déjà utilisé pour une autre demande.")
            return public(dict(existing))
        key,p,brief=parameters(data)
        est=estimate(data)
        con.execute("BEGIN IMMEDIATE")
        try:
            existing=con.execute("SELECT * FROM requests WHERE id=?",(key,)).fetchone()
            if existing:
                if existing["digest"]!=digest:raise ValueError("Identifiant déjà utilisé.")
                con.commit();return public(dict(existing))
            if con.execute("SELECT count(*) FROM requests WHERE state IN ('submitting','uncertain')").fetchone()[0]>=5:
                raise ValueError("Vérifiez les demandes incertaines avant de poursuivre.")
            con.execute("INSERT INTO requests VALUES(?,?,?,'submitting',NULL,?,?)",
                (key,digest,brief[:100],time.time(),json.dumps(est)))
            con.commit()
        except BaseException:con.rollback();raise
    try:
        mission=creative.create(brief,p["model"],data["strategy"],data["duration"],p["chant"],p["image"],p["music"],p["video"],True,p["personal_voice"],None,p["critic_model"],p["auto_repair"])
        with db() as con:con.execute("UPDATE requests SET mission=? WHERE id=?",(mission,key))
        queue.enqueue("creative",mission)
        with db() as con:con.execute("UPDATE requests SET state='queued' WHERE id=?",(key,))
        queue.start()
    except Exception:
        with db() as con:con.execute("UPDATE requests SET state='uncertain' WHERE id=?",(key,))
    with db() as con:return public(dict(con.execute("SELECT * FROM requests WHERE id=?",(key,)).fetchone()))

def public(row):
    out={k:row[k] for k in ("id","title","state","created")}
    out["estimate"]=json.loads(row["estimate"])
    if row["mission"]:
        try:
            r=creative.read(row["mission"])
            out["production"]=r["state"]
            q=r.get("quality") or {}; summary=r.get("quality_summary") or {}
            out["quality"]={"review":bool(q.get("model")),"max_corrections":2 if q.get("repair") else 0,
                "attempted":summary.get("attempted"),"final_review_required":bool(summary)}
            out["stages"]=[{"name":k,"state":x.get("status"),"seconds":x.get("seconds")} for k,x in r.get("stages",{}).items()]
        except (OSError,ValueError,KeyError):out["production"]="non confirmée"
    return out

def listing():
    with db() as con:rows=[dict(x) for x in con.execute("SELECT * FROM requests ORDER BY created DESC LIMIT 100")]
    return [public(x) for x in rows]
