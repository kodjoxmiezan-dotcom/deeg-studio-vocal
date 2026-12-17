"""Directeur pédagogique local, avec points d'arrêt et reprise explicite.
Les pièces complémentaires éclairent le cours mais ne remplacent pas les sources validées.
"""
import json
import os
import hashlib
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4
import studio_pedagogique as p
import dossier_pedagogique as d
import scenarisation_pedagogique as s
import exercices_pedagogiques as ex
import exercices_complementaires as extra
import documents_pedagogiques as docs
import comfy_studio as storage
import projets_montage as pm

TEXT={".docx",".pdf",".txt",".md"}
def root(key):return p.folder(key)/"direction"
def path(key,mission):return root(key)/(pm.checked(mission)+".json")
def seal(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def project_seal(r):return seal(r)
def read(key,mission):
    x=json.loads(path(key,mission).read_text(encoding="utf8"))
    if x["project"]!=key or x["id"]!=mission:raise ValueError("Mission incohérente.")
    for v in x["pieces"]:
        if pm.digest(d.retrieve(key,v["reference"]))!=v["sha256"]:raise ValueError("Pièce sélectionnée modifiée.")
    return x
def save(x):storage.write_json(path(x["project"],x["id"]),x)
@contextmanager
def locked(key):
    root(key).mkdir(parents=True,exist_ok=True)
    lock=root(key)/".direction.lock"
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError:raise ValueError("Direction déjà active ou interrompue ; vérifier le verrou local avant reprise.")
    os.close(fd)
    try:yield
    finally:lock.unlink(missing_ok=True)
def verify_project(x):
    r=p.read(x["project"])
    if project_seal(r)!=x["project_sha256"]:raise ValueError("Le projet a été modifié dans un autre atelier. Créez une nouvelle mission après vérification.")
    return r
def create(key,model,brief,references,consent):
    if consent is not True:raise ValueError("Autorisez l'exploitation locale des pièces sélectionnées.")
    brief=p.text(brief,2000,"mission")
    if model not in p.planner.models():raise ValueError("Modèle local disponible requis.")
    refs=references or []
    if not isinstance(refs,list) or len(refs)>12 or len(refs)!=len(set(refs)):raise ValueError("Douze références distinctes maximum.")
    with locked(key):
        r=p.read(key)
        if r["state"]!="sources_importees":raise ValueError("Le directeur démarre sur un nouveau projet dont la fiche n'a pas été produite.")
        selected=[];context=[];total=0
        byref={v["reference"]:v for v in d.inventory(key)}
        for ref in refs:
            if ref not in byref:raise ValueError("Pièce non reconnue.")
            v=byref[ref];src=Path(d.retrieve(key,ref))
            usage="reference_a_exploiter_manuellement"
            if v["role"]=="Documentation complémentaire" and src.suffix.lower() in TEXT:
                content=p.extract(src);total+=len(content)
                if total>12000:raise ValueError("Documentation complémentaire limitée à 12 000 caractères.")
                context.append({"nom":v["name"],"texte":content,"consignes":v["notes"]})
                usage="contexte_textuel_local"
            selected.append({"reference":ref,"nom":v["name"],"role":v["role"],"sha256":v["sha256"],"usage":usage})
        x={"id":uuid4().hex,"project":key,"model":model,"brief":brief,"pieces":selected,"context":context,
           "project_sha256":project_seal(r),"state":"a_analyser","journal":[]}
        save(x);return x["id"]
def transition(x,state,message):
    x["state"]=state;x["journal"].append(message);save(x)
def analyze(key,mission):
    with locked(key):
        x=read(key,mission);verify_project(x)
        if x["state"]!="a_analyser":raise ValueError("Analyse déjà effectuée ou étape non disponible.")
        names,rows=p.analyze(key,x["model"])
        x.update(rubrics=names,evidence=rows)
        transition(x,"rubriques_a_valider","Modèle étudié. Approbation des rubriques requise.")
        return names,rows
def draft(key,mission,rubrics,confirmed):
    if confirmed is not True:raise ValueError("Validez les rubriques.")
    with locked(key):
        x=read(key,mission);verify_project(x)
        if x["state"]!="rubriques_a_valider":raise ValueError("Étape non disponible.")
        # p.draft writes the project's draft; a crash between writes fails closed.
        raw=p.draft(key,x["model"],rubrics,True,{"mission":x["brief"],"documentation":x["context"]})
        x["project_sha256"]=project_seal(p.read(key));x["draft"]=raw
        transition(x,"fiche_a_valider","Fiche proposée. Vérification pédagogique requise.")
        return raw
def approve(key,mission,raw,confirmed):
    if confirmed is not True:raise ValueError("Validez la fiche et ses réponses.")
    with locked(key):
        x=read(key,mission);verify_project(x)
        if x["state"]!="fiche_a_valider":raise ValueError("Étape non disponible.")
        p.approve(key,raw,True);x["project_sha256"]=project_seal(p.read(key))
        x["fiche_sha256"]=s.fingerprint(s.approved(key));x["draft"]=raw
        transition(x,"fiche_validee","Fiche approuvée. Préparation des livrables autorisée à la demande.")
        return x
def prepare(key,mission,teacher,room,pace,thinking,count,consent):
    if consent is not True:raise ValueError("Autorisez la préparation locale des livrables.")
    with locked(key):
        x=read(key,mission);verify_project(x)
        if x["state"] not in ("fiche_validee","preparation"):raise ValueError("Étape non disponible.")
        if int(count)!=count or not 2<=count<=12:raise ValueError("Nombre d'exercices invalide.")
        config={"teacher":teacher,"room":room or "","pace":float(pace),"thinking":float(thinking),"count":int(count)}
        if x.get("config") and x["config"]!=config:raise ValueError("Paramètres déjà enregistrés ; reprendre avec les mêmes choix.")
        x["config"]=config;transition(x,"preparation","Préparation des livrables, reprise des résultats déjà enregistrés.")
        steps=(("storyboard",lambda:s.prepare(key,teacher,room,pace,thinking,True)),
               ("documents",lambda:list(docs.documents(key,True))),
               ("quiz",lambda:ex.generate(key,x["model"],count)),
               ("extra",lambda:extra.generate(key,x["model"],count)))
        for name,run in steps:
            if name not in x:
                verify_project(x);x[name]=run();save(x)
        transition(x,"livrables_a_valider","Storyboard et deux banques proposés. Documents exportés. Approbation des activités et du scénario requise.")
        return x
def finalize(key,mission,quiz,complement,confirmed):
    if confirmed is not True:raise ValueError("Validez le scénario et les deux banques d'exercices.")
    with locked(key):
        x=read(key,mission);r=verify_project(x)
        if x["state"] not in ("livrables_a_valider","validation_en_cours"):raise ValueError("Étape non disponible.")
        ex.checked(json.loads(quiz),r["content"]["cours"])
        extra.check(json.loads(complement),r["content"]["cours"])
        signature=seal([quiz,complement])
        if x.get("review_sha256") and x["review_sha256"]!=signature:raise ValueError("Validation déjà commencée avec d'autres textes.")
        x.update(review_sha256=signature,quiz=quiz,extra=complement);transition(x,"validation_en_cours","Enregistrement des livrables approuvés.")
        if "story_path" not in x:
            _,x["story_path"]=s.validate(key,x["storyboard"],True);save(x)
        if "bank" not in x:x["bank"]=ex.approve(key,quiz,True);save(x)
        if "extra_bank" not in x:x["extra_bank"]=extra.approve(key,complement,True);save(x)
        transition(x,"preproduction_validee","Livrables pédagogiques validés. Les scènes, voix et moteurs doivent encore être configurés et examinés.")
        return x
def choices(key):
    if not key:return []
    result=[]
    for f in root(key).glob("*.json"):
        try:x=read(key,f.stem);result.append((x["brief"][:80]+" · "+x["state"],x["id"]))
        except (ValueError,OSError,KeyError,TypeError):continue
    return sorted(result)
