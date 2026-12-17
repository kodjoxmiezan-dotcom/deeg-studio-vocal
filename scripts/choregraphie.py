"""Pilote de chorégraphie sur workflow local image+musique, sans repli simulé."""
import json
import math
from pathlib import Path
from uuid import uuid4
import creation as c
import comfy_studio as comfy
import cinema_agents as cinema
import personnages_prives as actors
import direction_africaine as da
import projets_montage as pm
import montage as m

def root():return c.OUT.parent/"missions-danse"
def path(key):return root()/(pm.checked(key)+".json")
def read(key):return json.loads(path(key).read_text(encoding="utf8"))
def write(r):comfy.write_json(path(r["id"]),r)
def jobs():return sorted(p.stem for p in root().glob("*.json") if len(p.stem)==32)

def profiles():
    # Explicit dance classification in administrator-reviewed profile.
    result=[]
    for name in cinema.profiles():
        x=comfy.profile(name)
        if x.get("purpose")=="dance":result.append(name)
    return result

def create(actor,outfit,audio,start,length,profile,brief,consent):
    if consent is not True:raise ValueError("Autorisez l'utilisation locale des images et de la musique.")
    if profile not in profiles():raise ValueError("Profil de danse local approuvé requis.")
    if not isinstance(brief,str) or len(brief)>700:raise ValueError("Consigne limitée à 700 caractères.")
    start=float(start);length=int(length)
    if not math.isfinite(start) or start<0 or not 5<=length<=30:raise ValueError("Extrait de 5 à 30 secondes requis.")
    image=actors.resolve(actor,outfit)
    character=actors.load(actor)["character"]
    ch,o=actors.outfit_check(character,outfit)
    src=Path(audio)
    if not src.is_file() or src.stat().st_size>128*1024**2 or src.suffix.lower() not in (".wav",".mp3",".m4a",".flac",".aac"):
        raise ValueError("Musique locale de 128 Mio maximum.")
    if start+length>cinema.probe(src,"audio")+.01:raise ValueError("Extrait au-delà de la musique.")
    if not comfy.validate_profile(profile,"Local",True)["compatible_noeuds"]:raise ValueError("Nœuds vidéo manquants.")
    wav=c.destination("danse-musique","wav")
    m.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe","-ss",str(start),"-i",str(src.resolve()),"-t",str(length),
           "-vn","-ar","48000","-ac","2","-c:a","pcm_s16le",str(wav)])
    if abs(cinema.probe(wav,"audio")-length)>.05:raise ValueError("Durée audio non conforme.")
    prompt=("Full body dance, preserve the same people, faces, clothes and setting as the reference image; natural rhythm. "
            +ch["prompt"]+"; "+o["prompt"]+". "+("Age-appropriate school performance, non-sexual choreography. " if ch["age"]=="ado" else "")+brief)
    r={"id":uuid4().hex,"actor":actor,"outfit":outfit,"image_sha":pm.digest(image),
       "music":pm.store(wav),"duration":length,"profile":profile,
       "profile_sha":pm.digest(comfy.root()/"profils"/(profile+".json")),
       "prompt":prompt[:2000],"state":"prepare"}
    write(r);return r["id"]

def execute(key):
    r=read(key)
    if r["state"] in ("a_valider","valide"):return r
    if r["state"]=="soumission_incertaine":raise ValueError("Vérifiez ComfyUI avant toute nouvelle demande.")
    image=actors.resolve(r["actor"],r["outfit"])
    if pm.digest(image)!=r["image_sha"] or pm.digest(comfy.root()/"profils"/(r["profile"]+".json"))!=r["profile_sha"]:
        raise ValueError("Référence ou profil modifié.")
    audio=pm.resolve_asset(r["music"])
    if r["state"]=="prepare":
        r["state"]="soumission_incertaine";write(r)
        job=comfy.submit(r["profile"],"Local",r["prompt"],"",42,r["duration"],True,str(image),audio_reference=audio)
        r.update(state="soumis",job=job);write(r)
    if r["state"] not in ("soumis","attente"):raise ValueError("Mission non relançable.")
    message,files=comfy.collect(r["job"],True)
    if not files:
        r["state"]="attente" if not any(x in message for x in ("échoué","aucune sortie","incertaine")) else "echec"
        r["message"]=message;write(r);return r
    if len(files)!=1:raise ValueError("Un seul plan MP4 est attendu.")
    source=files[0]
    try:
        check=cinema.check_clip(source,r["duration"])
        # Original excerpt is the soundtrack; do not replace it with model audio.
        output=c.destination("danse","mp4")
        m.run(["ffmpeg","-nostdin","-v","error","-i",source,"-i",audio,"-map","0:v:0","-map","1:a:0",
               "-t",str(r["duration"]),"-vf","fps=25,scale=trunc(iw/2)*2:trunc(ih/2)*2","-c:v","libx264","-preset","veryfast",
               "-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",str(output)])
        v=cinema.probe(output,"video");a=cinema.probe(output,"audio")
        if abs(v-r["duration"])>.12 or abs(a-r["duration"])>.12:raise ValueError("Durée finale non conforme.")
        r.update(state="a_valider",output=str(output),output_sha=pm.digest(output),
                 report={"decode":check,"video_seconds":v,"audio_seconds":a,
                         "synchronisation_rythmique":"non mesuree","identite_et_tenue":"validation visuelle requise"})
    except Exception as exc:r.update(state="echec",message=str(exc)[:300])
    write(r);return r

def validate(key,confirmed):
    r=read(key)
    if confirmed is not True or r["state"]!="a_valider" or pm.digest(r["output"])!=r["output_sha"]:
        raise ValueError("Visionnage et validation de cette version requis.")
    r["state"]="valide";write(r);return r
