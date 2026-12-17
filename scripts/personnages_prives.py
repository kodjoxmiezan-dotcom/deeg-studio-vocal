"""Bibliothèque locale de personnages et variantes vestimentaires approuvées."""
import json
from pathlib import Path
from uuid import uuid4
from PIL import Image, ImageOps
import creation as c
import comfy_studio as storage
import projets_montage as pm
import direction_africaine as da

def root():return c.OUT.parent/".personnages-prives"

def load(key):
    key=pm.checked(key)
    r=json.loads((root()/key/"fiche.json").read_text(encoding="utf8"))
    if r["id"]!=key:raise ValueError("Fiche invalide.")
    return r

def choices():
    result=[]
    for f in root().glob("*/fiche.json"):
        try:
            x=load(f.parent.name);result.append((x["name"],x["id"]))
        except (OSError,ValueError,KeyError):continue
    return sorted(result)

def outfit_check(character,outfit):
    ch=da.entries("characters")[character];o=da.entries("outfits")[outfit]
    if (ch["age"]=="ado")!=o["school"]:
        raise ValueError("Tenue incompatible avec le rôle scolaire.")
    if character in ("eleve-g","eleve-f") and outfit in ("scolaire-g","scolaire-f","choreo-g","choreo-f") and character[-1]!=outfit[-1]:
        raise ValueError("Choisissez la tenue correspondant à la fiche.")
    return ch,o

def create(name,character,consent):
    if consent is not True:raise ValueError("Autorisation de création requise.")
    if not isinstance(name,str) or not 1<=len(name.strip())<=80:raise ValueError("Nom de personnage invalide.")
    if character not in da.entries("characters"):raise ValueError("Fiche inconnue.")
    key=uuid4().hex
    storage.write_json(root()/key/"fiche.json",{"id":key,"name":name.strip(),"character":character,"variants":{}})
    return key

def variant(key,outfit,image,consent):
    if consent is not True:raise ValueError("Confirmez les droits et l'identité visuelle de cette variante.")
    r=load(key);outfit_check(r["character"],outfit)
    if outfit in r["variants"]:raise ValueError("Variante déjà enregistrée : aucune substitution silencieuse.")
    src=Path(image)
    if not src.is_file() or src.stat().st_size>25*1024**2:raise ValueError("Image limitée à 25 Mio.")
    folder=root()/key
    with Image.open(src) as im:
        if im.format not in ("PNG","JPEG","WEBP") or max(im.size)>4096:raise ValueError("Image invalide.")
        im=ImageOps.exif_transpose(im).convert("RGB")
        target=folder/(uuid4().hex+".png")
        with target.open("xb") as f:im.save(f,format="PNG")
    try:
        r["variants"][outfit]={"file":target.name,"sha256":pm.digest(target),"approved_by_operator":True}
        storage.write_json(folder/"fiche.json",r)
    except BaseException:
        target.unlink(missing_ok=True);raise
    return r

def resolve(key,outfit):
    r=load(key);item=r["variants"].get(outfit)
    if not item or not item["approved_by_operator"]:raise ValueError("Variante non approuvée.")
    filename=item["file"]
    if Path(filename).name!=filename or not filename.endswith(".png"):raise ValueError("Chemin de variante interdit.")
    path=root()/key/filename
    if path.is_symlink() or pm.digest(path)!=item["sha256"]:raise ValueError("Image modifiée.")
    return path

def variants(key):
    if not key:return []
    return [(da.entries("outfits")[k]["label"],k) for k in load(key)["variants"]]
