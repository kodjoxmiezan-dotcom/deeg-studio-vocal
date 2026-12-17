"""Voix africaines : références privées, autorisations, qualification et casting.
Les cibles de recrutement ne deviennent jamais des voix disponibles implicitement.
"""
import json
import os
import tempfile
import time
from pathlib import Path
from uuid import uuid4
import projets_montage as pm
import voix_privee as private
import comfy_studio as storage
from preparer_reference_video import preparer

SAMPLE="Bonjour et bienvenue. Aujourd'hui, nous allons découvrir ensemble de nouvelles idées, avec confiance et enthousiasme."
TARGETS=Path(__file__).with_name("catalogue_voix_afrique.json")
SPOKEN={"narration calme","animation dynamique","dialogue naturel","présentation institutionnelle"}

def targets():
    return {x["id"]:x for x in json.loads(TARGETS.read_text(encoding="utf8"))["targets"]}

def root():return private.root()/"afrique"

def folder(key):
    if key not in targets():raise ValueError("Cible vocale inconnue.")
    return root()/key

def record(key):
    p=folder(key)/"fiche.json"
    r=json.loads(p.read_text(encoding="utf8"))
    if r["id"]!=key or not r["consent"] or not r["adult"] or not r["commercial"] or not r["rights"]:
        raise ValueError("Autorisation non établie.")
    ref=folder(key)/"reference.wav"
    if ref.is_symlink() or not ref.is_file() or pm.digest(ref)!=r["sha256"]:
        raise ValueError("Référence absente ou modifiée.")
    return r,ref

def enroll(key,name,speaker,source,start,rights,adult,commercial,consent):
    if key not in targets():raise ValueError("Cible vocale inconnue.")
    target=targets()[key]
    if not all(x is True for x in (adult,commercial,consent)):
        raise ValueError("Adulte, droits de clonage et d'exploitation commerciale explicites requis.")
    for value,limit in ((name,80),(speaker,80),(rights,1000)):
        if not isinstance(value,str) or not 3<=len(value.strip())<=limit:raise ValueError("Informations de provenance incomplètes.")
    if target["usage"] not in SPOKEN:
        raise ValueError("Le chant exige une qualification distincte ; ce registre ne qualifie que la parole.")
    src=Path(source).resolve(strict=True)
    if src.suffix.lower() not in (".wav",".mp3",".m4a",".flac",".ogg"):
        raise ValueError("Référence audio locale requise.")
    root().mkdir(parents=True,exist_ok=True)
    dest=folder(key)
    if dest.exists():raise ValueError("Profil existant : aucune substitution silencieuse.")
    with tempfile.TemporaryDirectory(dir=root()) as tmp:
        staged=Path(tmp)/"profil";staged.mkdir()
        ref=staged/"reference.wav"
        stats=preparer(src,ref,float(start),10)
        if stats["duree_secondes"]<9.9 or stats["part_ecretee"]>.005:
            raise ValueError("Extrait de dix secondes sans saturation requis.")
        r={"id":key,"name":name.strip(),"speaker":speaker.strip(),"rights":rights.strip(),"adult":True,
           "commercial":True,"consent":True,"sha256":pm.digest(ref),"source_sha256":pm.digest(src),
           "created":time.time(),"state":"importee","qualification":None}
        storage.write_json(staged/"fiche.json",r)
        if dest.exists():raise ValueError("Profil déjà présent.")
        os.rename(staged,dest)
    return "Référence importée ; produire et écouter un essai avant homologation."

def resolve(key,approved=True):
    r,ref=record(key)
    if approved:
        q=r.get("qualification") or {}
        sample=folder(key)/"essai.wav"
        if r["state"]!="homologuee" or q.get("reference_sha256")!=r["sha256"] or sample.is_symlink() or not sample.is_file() or pm.digest(sample)!=q.get("sample_sha256"):
            raise ValueError("Voix non homologuée ou essai modifié.")
    return r,ref

def qualify(key,consent):
    if consent is not True:raise ValueError("Autorisation de synthèse locale requise.")
    import casting_heritage as cast
    import qualification_voix as q
    import shutil
    r,ref=resolve(key,False)
    if r["state"] not in ("importee","a_ecouter"):raise ValueError("Profil homologué ou révoqué ; nouvel accord requis avant tout nouvel essai.")
    audio=cast.synthesize_reference(ref,SAMPLE,100)
    metrics=q.acoustic(audio)
    warnings=[]
    if metrics["rms_dbfs"]< -45:warnings.append("niveau faible")
    if metrics["clipping_fraction"]>.005:warnings.append("écrêtage")
    if metrics["voiced_windows"]<5:warnings.append("parole périodique insuffisante")
    target=folder(key)/"essai.wav"
    shutil.copyfile(audio,target)
    r.update(state="a_ecouter",qualification={"reference_sha256":r["sha256"],"sample_sha256":pm.digest(target),"metrics":metrics,"warnings":warnings,"text":SAMPLE})
    storage.write_json(folder(key)/"fiche.json",r)
    return r["qualification"],str(target)

def approve(key,digest,confirmed):
    r,_=resolve(key,False);q=r.get("qualification") or {};sample=folder(key)/"essai.wav"
    if confirmed is not True or r["state"]!="a_ecouter" or q.get("warnings") or digest!=q.get("sample_sha256") or not sample.is_file() or pm.digest(sample)!=digest:
        raise ValueError("Écoute et validation de l'essai exact sans alerte requises.")
    r["state"]="homologuee";storage.write_json(folder(key)/"fiche.json",r)
    return "Voix homologuée pour la parole uniquement."

def revoke(key,confirmed):
    if confirmed is not True:raise ValueError("Confirmez le retrait.")
    r,_=record(key)
    r["state"]="revoquee";storage.write_json(folder(key)/"fiche.json",r)
    return "Voix retirée du casting ; les productions antérieures restent intactes."

def available():
    result=[]
    for key,t in targets().items():
        try:r,_=resolve(key)
        except (OSError,ValueError,KeyError,TypeError):continue
        result.append({**t,"name":r["name"],"speaker":r["speaker"]})
    return result

def select(requests):
    """Exact requested country/usage/profile; no substitute or reuse of a speaker."""
    if not isinstance(requests,list) or not 1<=len(requests)<=4:raise ValueError("Un à quatre rôles requis.")
    pool=available()
    # Small deterministic backtracking avoids greedy failure when candidates overlap.
    def assign(i,used,rows):
        if i==len(requests):return rows
        x=requests[i]
        if set(x)!={"pays","usage","profil"} or x["usage"] not in SPOKEN:
            raise ValueError("Rôle parlé explicite requis.")
        for v in pool:
            if v["speaker"] in used or any(v[k]!=x[k] for k in x):continue
            found=assign(i+1,used|{v["speaker"]},rows+[v["id"]])
            if found is not None:return found
        return None
    result=assign(0,set(),[])
    if result is None:raise ValueError("Casting incomplet : aucune voix de remplacement non autorisée.")
    return result

def inventory():
    rows=[]
    for key,t in targets().items():
        try:r,_=record(key);state=r["state"]
        except (OSError,ValueError,KeyError,TypeError):state="a_recruter"
        rows.append({"id":key,"pays":t["pays"],"usage":t["usage"],"profil":t["profil"],"etat":state})
    return {"cibles":len(rows),"homologuees":len(available()),"profils":rows}
