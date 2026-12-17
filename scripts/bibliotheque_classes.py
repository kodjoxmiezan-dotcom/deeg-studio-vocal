"""Décors et distribution de classe réutilisables, références locales approuvées."""
import json
import shutil
import tempfile
from pathlib import Path
from uuid import uuid4
from PIL import Image, ImageOps
import studio_pedagogique as p
import scenarisation_pedagogique as s
import personnages_prives as persons
import projets_montage as pm
import comfy_studio as storage

ANGLES=("Vue générale","Depuis le tableau","Depuis le fond","Vue latérale")
def root():return p.root()/"bibliotheque-classes"
def room_folder(key):return root()/pm.checked(key)
def register(name,description,files,angles,consent):
    if consent is not True:raise ValueError("Autorisation d'utilisation des décors requise.")
    name=p.text(name,100,"nom");description=p.text(description,1000,"description")
    if not 1<=len(files or [])<=4 or len(angles or [])!=len(files) or len(set(angles))!=len(angles) or not set(angles)<=set(ANGLES):
        raise ValueError("Une à quatre vues distinctes et leur angle sont nécessaires.")
    key=uuid4().hex;root().mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root()) as tmp:
        stage=Path(tmp)/"room";stage.mkdir();views=[]
        for i,(src,angle) in enumerate(zip(files,angles)):
            src=Path(src).resolve(strict=True)
            if not src.is_file() or not 0<src.stat().st_size<=20*1024**2:raise ValueError("Image limitée à 20 Mio.")
            dest=stage/f"vue-{i+1}.png"
            with Image.open(src) as im:
                if im.format not in ("PNG","JPEG","WEBP") or max(im.size)>6000 or im.width*im.height>24_000_000:raise ValueError("Image incompatible.")
                im=ImageOps.exif_transpose(im).convert("RGB");im.thumbnail((1920,1920));im.save(dest)
            views.append({"angle":angle,"file":dest.name,"sha256":pm.digest(dest)})
        r={"id":key,"name":name,"description":description,"views":views,"approved_by_operator":True}
        storage.write_json(stage/"salle.json",r);stage.rename(room_folder(key))
    return key
def load(key):
    r=json.loads((room_folder(key)/"salle.json").read_text(encoding="utf8"))
    if r["id"]!=key or r["approved_by_operator"] is not True:raise ValueError("Salle non validée.")
    for v in r["views"]:
        if Path(v["file"]).name!=v["file"]:raise ValueError("Chemin interdit.")
        path=room_folder(key)/v["file"]
        if path.is_symlink() or pm.digest(path)!=v["sha256"]:raise ValueError("Vue modifiée.")
    return r
def choices():
    out=[]
    for f in root().glob("*/salle.json"):
        try:r=load(f.parent.name);out.append((r["name"],r["id"]))
        except (ValueError,OSError,KeyError):continue
    return sorted(out)
def room_preview(key):
    r=load(key)
    return [(str(room_folder(key)/v["file"]),v["angle"]) for v in r["views"]]
def add_to_project(project,room):
    """Copy a room's references into a new project revision only before fiche creation."""
    r=p.read(project);decor=load(room)
    if r["state"]!="sources_importees":raise ValueError("Associez le décor avant de générer la fiche ; créer un nouveau projet si nécessaire.")
    if any(x["role"]=="salle_classe" for x in r["sources"]):raise ValueError("Le projet contient déjà des références de classe.")
    created=[]
    try:
        for i,v in enumerate(decor["views"]):
            name=f"decor-{i+1}.png";dest=p.folder(project)/name
            with dest.open("xb") as out:
                created.append(dest)
                with (room_folder(room)/v["file"]).open("rb") as src:shutil.copyfileobj(src,out)
            if pm.digest(dest)!=v["sha256"]:raise ValueError("Copie incohérente.")
            r["sources"].append({"role":"salle_classe","name":decor["name"]+" — "+v["angle"],"file":name,"sha256":v["sha256"]})
        r["decor_library"]=room;p.write(r)
    except BaseException:
        for dest in created:dest.unlink(missing_ok=True)
        raise
    return r["sources"]

def cast_plan(project,storyboard,room,characters,outfits,consent):
    if consent is not True:raise ValueError("Confirmez les références de décor et les personnages fictifs ou autorisés.")
    x=s.read_storyboard(project,storyboard);decor=load(room)
    if x.get("room") and x["room"]["sha256"] not in {v["sha256"] for v in decor["views"]}:raise ValueError("La salle choisie ne correspond pas au storyboard validé.")
    if len(characters or [])!=3 or len(set(characters))!=3 or len(outfits or [])!=3:raise ValueError("Trois personnages distincts requis.")
    cast=[]
    for i,(key,outfit) in enumerate(zip(characters,outfits)):
        record=persons.load(key)
        expected=("prof-f" if x["teacher"]=="Enseignante" else "prof",) if i==0 else ("eleve-g","eleve-f")
        if record["character"] not in expected:raise ValueError("Personnage incompatible avec le rôle.")
        if i and outfit not in ("scolaire-g","scolaire-f"):raise ValueError("Ce parcours secondaire exige une tenue scolaire validée.")
        path=persons.resolve(key,outfit)
        cast.append({"role":[x["teacher"],"Élève A","Élève B"][i],"character":key,"outfit":outfit,"sha256":pm.digest(path)})
    if len({v["sha256"] for v in cast})!=3:raise ValueError("Portraits distincts requis.")
    views={v["angle"]:v for v in decor["views"]}
    shots=[]
    for shot in x["shots"]:
        desired="Depuis le fond" if shot["role"]==x["teacher"] else "Depuis le tableau" if shot["kind"]=="parole" else "Vue générale"
        angle=desired if desired in views else next(iter(views))
        shots.append({"id":shot["id"],"role":shot["role"],"kind":shot["kind"],"angle_reference":angle,"sha256_decor":views[angle]["sha256"],
                      "action":shot["action"],"texte":shot["texte"],"frames_estimees":shot["frames"]})
    plan={"project":project,"storyboard_sha256":pm.digest(storyboard),"fiche_sha256":x["fiche_sha256"],
          "room":room,"views":decor["views"],"cast":cast,"shots":shots,"state":"references_validees",
          "note":"Références et angles souhaités uniquement ; aucun plan généré ni continuité visuelle certifiée. Le casting pilote concerne le secondaire."}
    dest=p.folder(project)/"distribution"/(uuid4().hex+".json")
    storage.write_json(dest,plan)
    return plan
