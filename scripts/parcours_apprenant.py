"""Parcours apprenant local : phases approuvées, exercices et tuteur du même cours."""
import json
import math
from pathlib import Path
from uuid import uuid4
import studio_pedagogique as p
import scenarisation_pedagogique as s
import exercices_pedagogiques as ex
import cinema_agents as cinema
import projets_montage as pm
import comfy_studio as storage

def root(key):return p.folder(key)/"parcours"

def publish(key,storyboard,bank,films,reports,consent):
    if consent is not True:raise ValueError("Validez la qualité pédagogique et audiovisuelle de toutes les phases et de la banque.")
    r=s.approved(key);x=s.read_storyboard(key,storyboard)
    ex.load(key,bank)
    phases=sorted({v["phase"] for v in x["shots"]})
    if len(films or [])!=len(phases) or len(reports or [])!=len(phases):
        raise ValueError("Une vidéo et son rapport par phase sont requis, en ordre pédagogique.")
    digest=pm.digest(storyboard);items=[]
    for phase,film,report in zip(phases,films,reports):
        src=Path(report).resolve(strict=True);v=Path(film).resolve(strict=True)
        if not src.is_file() or not 0<src.stat().st_size<=1024*1024 or not v.is_file() or v.suffix.lower()!=".mp4" or not 0<v.stat().st_size<=256*1024**2:raise ValueError("Rapport ou vidéo non conforme.")
        y=json.loads(src.read_text(encoding="utf8"))
        if y.get("project")!=key or y.get("fiche_sha256")!=x["fiche_sha256"] or y.get("storyboard_sha256")!=digest or y.get("phase")!=phase or y.get("state")!="a_valider" or y.get("output_sha256")!=pm.digest(v):
            raise ValueError("Rapport et vidéo non concordants pour la phase "+str(phase))
        duration=float(y["seconds"])
        if not math.isfinite(duration) or not 0<duration<=300:raise ValueError("Durée invalide.")
        if abs(cinema.probe(v,"video")-duration)>.15 or abs(cinema.probe(v,"audio")-duration)>.3:raise ValueError("Durées non conformes.")
        cinema.check_clip(v,duration)
        asset=pm.store(v)
        if asset.split(".")[0]!=y["output_sha256"]:raise ValueError("Vidéo modifiée pendant la copie.")
        items.append({"phase":phase,"title":r["approved"]["phases"][phase-1]["titre"],"asset":asset,
                      "seconds":duration,"report_sha256":pm.digest(src),
                      "illustrated":any(z["mode"]=="tableau_illustre" for z in y["plans"])})
    rec={"id":uuid4().hex,"project":key,"title":r["title"],"discipline":r["discipline"],"level":r["level"],
        "fiche_sha256":s.fingerprint(r),"storyboard_sha256":digest,"bank":bank,"phases":items,
        "state":"approuve_par_operateur","note":"Parcours local. Approbation déclarée par l'opérateur, pas homologation automatique."}
    storage.write_json(root(key)/(rec["id"]+".json"),rec)
    return rec

def load(key,release):
    r=s.approved(key)
    x=json.loads((root(key)/(pm.checked(release)+".json")).read_text(encoding="utf8"))
    if x["project"]!=key or x["id"]!=release or x["state"]!="approuve_par_operateur" or x["fiche_sha256"]!=s.fingerprint(r):raise ValueError("Parcours non valide ou fiche modifiée.")
    ex.load(key,x["bank"])
    for v in x["phases"]:pm.resolve_asset(v["asset"])
    return x
def choices(key):
    if not key:return []
    result=[]
    for path in root(key).glob("*.json"):
        try:r=load(key,path.stem);result.append((r["title"]+" — "+r["id"][:8],r["id"]))
        except (ValueError,OSError,KeyError):continue
    return sorted(result)
def video(key,release,phase):
    r=load(key,release)
    v=next((v for v in r["phases"] if v["phase"]==phase),None)
    if not v:raise ValueError("Phase inconnue.")
    return pm.resolve_asset(v["asset"]),("Support illustré inclus." if v["illustrated"] else "Plans d'activité importés."),v["title"]
def start(key,release):
    r=load(key,release)
    return ex.start(key,r["bank"])
def tutor(key,release,model,question,answer="",previous=""):
    load(key,release)
    return p.tutor(key,model,question,answer,previous)
