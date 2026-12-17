"""Plans collectifs : soumission locale unique, sur référence de scène approuvée."""
import json
import math
import os
from pathlib import Path
from uuid import uuid4
import studio_pedagogique as p
import scenarisation_pedagogique as s
import comfy_studio as comfy
import cinema_agents as cinema
import projets_montage as pm
from PIL import Image

def profiles():
    found=[]
    for name in comfy.profiles():
        try:
            x=comfy.profile(name);bindings=set(x["bindings"])
            if x["kind"]=="video" and x.get("purpose")=="classroom" and {"reference","prompt","duration"}<=bindings and "audio_reference" not in bindings:found.append(name)
        except (ValueError,OSError,KeyError,TypeError):continue
    return found

def path(key,job):return p.folder(key)/"activites-video"/(pm.checked(job)+".json")

def create(key,storyboard,shot_id,reference,profile,consent):
    if consent is not True:raise ValueError("Confirmez les droits sur la référence de scène et autorisez le calcul local.")
    x=s.read_storyboard(key,storyboard)
    shot=next((v for v in x["shots"] if v["id"]==shot_id and v["kind"]!="parole"),None)
    if not shot:raise ValueError("Choisissez un plan d'activité non parlé.")
    if profile not in profiles():raise ValueError("Profil vidéo local de classe compatible requis.")
    if not comfy.validate_profile(profile,"Local",True)["compatible_noeuds"]:raise ValueError("Nœuds manquants.")
    ref=Path(reference).resolve(strict=True)
    if ref.suffix.lower() not in (".png",".jpg",".jpeg",".webp") or not 0<ref.stat().st_size<=20*1024**2:raise ValueError("Image de référence non conforme.")
    with Image.open(ref) as im:
        if im.format not in ("PNG","JPEG","WEBP") or max(im.size)>4096 or im.width*im.height>16_000_000:raise ValueError("Image incompatible.")
        im.verify()
    seconds=shot["frames"]/25
    if not 1<=seconds<=30:raise ValueError("Plan de 1 à 30 secondes requis ; les prises de notes plus longues doivent être filmées/importées séparément.")
    prompt={"recherche":"Students quietly think and discuss, natural subtle movements, no visible speaking close-up.",
            "activite":"Students work together on their assigned classroom task, natural restrained gestures.",
            "notes":"Students write notes in notebooks, realistic hand movements, no readable generated text.",
            "exercice":"Students work individually in notebooks, calm classroom, natural hand movements."}[shot["kind"]]
    job=uuid4().hex
    r={"id":job,"project":key,"storyboard":str(Path(storyboard).resolve()),"storyboard_sha256":pm.digest(storyboard),
       "fiche_sha256":x["fiche_sha256"],"shot":shot["id"],"frames":shot["frames"],"phase":shot["phase"],
       "reference":pm.store(ref),"profile":profile,"profile_sha256":pm.digest(comfy.root()/"profils"/(profile+".json")),
       "prompt":"Keep exactly the classroom, characters, clothing and camera of the approved reference. "+prompt+" Stable camera. Do not add lettering or change identities.",
       "state":"prepare"}
    comfy.write_json(path(key,job),r);return job

def read(key,job):
    r=json.loads(path(key,job).read_text(encoding="utf8"))
    if r["id"]!=job or r["project"]!=key:raise ValueError("Mission invalide.")
    x=s.read_storyboard(key,r["storyboard"])
    if x["fiche_sha256"]!=r["fiche_sha256"] or pm.digest(r["storyboard"])!=r["storyboard_sha256"]:raise ValueError("Storyboard modifié.")
    return r

def advance(key,job,consent):
    if consent is not True:raise ValueError("Autorisation de calcul local requise.")
    f=path(key,job);lock=f.with_suffix(".lock")
    try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
    except FileExistsError:raise ValueError("Mission déjà active ou interrompue : vérifier localement avant reprise.")
    try:
        os.close(fd)
        r=read(key,job)
        if r["state"] in ("a_valider","valide"):return r,pm.resolve_asset(r["video"])
        if r["state"]=="prepare":
            if r["profile"] not in profiles() or pm.digest(comfy.root()/"profils"/(r["profile"]+".json"))!=r["profile_sha256"]:raise ValueError("Profil modifié.")
            ref=pm.resolve_asset(r["reference"])
            r["state"]="soumission_incertaine";comfy.write_json(f,r)
            r["task"]=comfy.submit(r["profile"],"Local",r["prompt"],"",r["shot"],math.ceil(r["frames"]/25),True,ref)
            r["state"]="soumis";comfy.write_json(f,r)
        if r["state"]!="soumis":raise ValueError("Soumission incertaine : pas de nouvelle génération automatique.")
        msg,files=comfy.collect(r["task"],True)
        if not files:return {**r,"message":msg},None
        if len(files)!=1:raise ValueError("Une seule sortie MP4 requise.")
        cinema.check_clip(files[0],r["frames"]/25)
        r["video"]=pm.store(files[0]);r["state"]="a_valider";comfy.write_json(f,r)
        return r,pm.resolve_asset(r["video"])
    finally:lock.unlink(missing_ok=True)

def approve(key,job,consent):
    if consent is not True:raise ValueError("Visionnage et contrôle visuel explicites requis.")
    r=read(key,job)
    if r["state"]!="a_valider":raise ValueError("Aucune vidéo à approuver.")
    video=pm.resolve_asset(r["video"]);cinema.check_clip(video,r["frames"]/25)
    r["state"]="valide";comfy.write_json(path(key,job),r)
    return video
