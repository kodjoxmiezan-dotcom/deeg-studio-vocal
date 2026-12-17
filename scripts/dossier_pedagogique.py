"""Dossier central de mission pédagogique : ressources privées et état des livrables."""
import json
import shutil
import tempfile
from pathlib import Path
from uuid import uuid4
import studio_pedagogique as p
import scenarisation_pedagogique as s
import parcours_apprenant as learn
import exercices_pedagogiques as ex
import exercices_complementaires as extra
import projets_montage as pm
import comfy_studio as storage

FORMATS={
 "document":{".docx",".pdf",".txt",".md",".xlsx",".csv",".pptx",".html"},
 "image":{".png",".jpg",".jpeg",".webp"},
 "audio":{".wav",".mp3",".flac",".m4a",".aac"},
 "video":{".mp4",".mov",".mkv",".webm"},
 "archive":{".zip"}}
ROLES=("Documentation complémentaire","Référence visuelle","Voix ou musique","Ambiance de classe","Séquence filmée","Autre ressource")
def folder(key):return p.folder(key)/"pieces"
def add(key,files,role,notes,consent):
    if consent is not True:raise ValueError("Autorisez la copie locale des pièces et confirmez vos droits.")
    p.read(key)
    if role not in ROLES or not isinstance(notes,str) or len(notes)>1500 or not 1<=len(files or [])<=12:raise ValueError("Dépôt non conforme.")
    root=folder(key);root.mkdir(parents=True,exist_ok=True)
    batch=uuid4().hex;records=[];total=0
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage=Path(tmp)/"lot";stage.mkdir()
        for i,f in enumerate(files,1):
            src=Path(f).resolve(strict=True);ext=src.suffix.lower()
            kind=next((k for k,exts in FORMATS.items() if ext in exts),None)
            size=src.stat().st_size
            if not kind or not src.is_file() or not 0<size<=(25*1024**2 if kind in ("document","image") else 256*1024**2):raise ValueError("Format ou taille non pris en charge.")
            total+=size
            if total>512*1024**2:raise ValueError("Lot limité à 512 Mio.")
            dest=stage/(str(i)+ext);shutil.copyfile(src,dest)
            if dest.stat().st_size!=size:raise ValueError("Source modifiée pendant la copie.")
            records.append({"id":str(i),"file":dest.name,"name":src.name,"role":role,"kind":kind,"bytes":size,"sha256":pm.digest(dest),"notes":notes})
        storage.write_json(stage/"lot.json",{"project":key,"id":batch,"items":records})
        stage.rename(root/batch)
    return batch

def load(key,batch):
    p.read(key);root=folder(key)/pm.checked(batch)
    r=json.loads((root/"lot.json").read_text(encoding="utf8"))
    if r["project"]!=key or r["id"]!=batch:raise ValueError("Lot invalide.")
    for item in r["items"]:
        if Path(item["file"]).name!=item["file"]:raise ValueError("Chemin non autorisé.")
        v=root/item["file"]
        if not v.is_file() or v.is_symlink() or pm.digest(v)!=item["sha256"]:raise ValueError("Pièce modifiée ou absente.")
    return r

def inventory(key):
    p.read(key);result=[]
    for file in sorted(folder(key).glob("*/lot.json")):
        r=load(key,file.parent.name)
        for item in r["items"]:result.append({**item,"batch":r["id"],"reference":r["id"]+"/"+item["id"]})
    return result
def retrieve(key,reference):
    batch,item=reference.split("/")
    r=load(key,batch);v=next((x for x in r["items"] if x["id"]==item),None)
    if not v:raise ValueError("Pièce inconnue.")
    return str(folder(key)/batch/v["file"])

def inspect_text(key,reference,consent):
    if consent is not True:raise ValueError("Autorisez la lecture locale.")
    return p.extract(retrieve(key,reference))

def status(key):
    r=p.read(key)
    rows=[["Sources du cours et modèle","Vérifiées"],["Fiche pédagogique",r["state"]],["Pièces complémentaires",str(len(inventory(key)))]]
    stories=[];banks=[];complement=[];releases=[]
    if r.get("state")=="fiche_validee":
        for f in sorted((p.folder(key)/"storyboards").glob("*.json")):
            try:x=s.read_storyboard(key,f);stories.append((f"{len(x['shots'])} plans · {f.stem[:8]}",str(f)))
            except (ValueError,OSError,KeyError,TypeError):continue
        for sub,reader,out in (("exercices",ex.load,banks),("exercices-complementaires",extra.load,complement)):
            for f in sorted((p.folder(key)/sub).glob("*.json")):
                try:reader(key,f.stem);out.append((f"Banque {f.stem[:8]}",f.stem))
                except (ValueError,OSError,KeyError,TypeError):continue
        releases=learn.choices(key)
    rows.extend([["Storyboards valides",str(len(stories))],["Banques principales validées",str(len(banks))],
                 ["Banques complémentaires validées",str(len(complement))],["Parcours locaux approuvés",str(len(releases))]])
    step="Importer et étudier le modèle" if r["state"]=="sources_importees" else "Relire et valider la fiche" if r["state"]!="fiche_validee" else "Construire et valider le storyboard" if not stories else "Préparer les plans, monter et examiner les phases ; valider les exercices" if not releases else "Vérifier les droits de diffusion et exporter"
    return {"title":r["title"],"rows":rows,"next":step,"stories":stories,"banks":banks,"complement":complement,"releases":releases}
