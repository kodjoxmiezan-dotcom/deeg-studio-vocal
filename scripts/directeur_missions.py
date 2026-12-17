"""Premier directeur de missions autonome : graphe déterministe, audit et reprise.
Les étapes non raccordées sont explicitement bloquées et jamais simulées comme livrées.
"""
from pathlib import Path
import hashlib
import json
import math
import time
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
import creation as c
import montage as m
import regie
import projets_montage as pm
import comfy_studio as storage
import voix_privee as voice

MODES=("Clip illustré sur musique fournie","Clip illustré instrumental local",
       "Clip IA chanté avec ma voix","Film IA à plusieurs personnages")
QUALITY={"Rapide":("Paysage 16:9",2),"Équilibrée":("Paysage 16:9",3),"Qualité":("Paysage 16:9",4)}
# Only first two modes have a complete executor. No silent downgrade to instrumental.
BLOCKED={
    MODES[2]:["composition ACE-Step automatique","conversion chantée Seed-VC","animation vidéo et synchronisation labiale"],
    MODES[3]:["scénario structuré multi-personnages","casting voix et dialogues","continuité visuelle et animation multi-personnages"]
}


def root():
    return c.OUT.parent/"missions-studio"


def path(key):
    return root()/(pm.checked(key)+".json")


def write(rec):
    storage.write_json(path(rec["id"]),rec)


def list_missions():
    return [p.stem for p in sorted(root().glob("*.json"),key=lambda x:x.stat().st_mtime,reverse=True)]


def read(key):
    return json.loads(path(key).read_text(encoding="utf8"))


def estimate(mode, quality, length, count):
    """Observed time per second of media, from completed jobs on this installation."""
    if mode not in MODES or quality not in QUALITY:
        raise ValueError("Mode ou qualité inconnu.")
    if mode in BLOCKED:
        return {"statut":"non estimable", "raison":"moteurs non raccordés", "manquants":BLOCKED[mode]}
    samples=[]
    for key in list_missions()[:100]:
        try:
            rec=read(key)
            if rec["mode"]==mode and rec["quality"]==quality and rec["state"] in ("a_valider","valide") and rec.get("elapsed",0)>0 and rec["length"]>0:
                samples.append(rec["elapsed"]/rec["length"])
        except (OSError,ValueError,KeyError,TypeError):
            continue
    if not samples:
        return {"statut":"à calibrer", "raison":"aucune mission mesurée sur ce poste ; pas de durée inventée"}
    samples.sort()
    typical=samples[len(samples)//2]*length
    return {"statut":"indicatif","secondes_min":round(typical*.7,1),
            "secondes_max":round(max(samples[-1]*length,typical*1.5),1),"mesures":len(samples),
            "note":"Dépend de la résolution, des médias, de la charge et des moteurs."}


def plan(mode, quality, length, count):
    if mode not in MODES or quality not in QUALITY or not 1<=int(length)<=300:
        raise ValueError("Paramètres de mission invalides.")
    steps=["directeur","ressources","scenariste","musique","monteur","controle_technique","validation_finale"]
    if mode in BLOCKED:
        steps=["directeur","ressources","scenariste","compositeur","casting_vocal","realisateur","monteur",
               "controle_son","controle_image","controle_synchronisation","controle_artistique","validation_finale"]
    return {"mode":mode,"quality":quality,"duration":length,"agents":steps,"estimation":estimate(mode,quality,length,count),
            "manquants":BLOCKED.get(mode,[]),"cout_generation":"aucune API payante autorisée"}


def stage(rec,name,fn):
    item=rec["stages"].setdefault(name,{})
    item.update(status="en_cours")
    write(rec)
    t=time.monotonic()
    try:
        result=fn()
        item.update(status="reussi",elapsed=round(time.monotonic()-t,3),result=result)
        write(rec)
        return result
    except Exception as exc:
        item.update(status="echec",elapsed=round(time.monotonic()-t,3),error=str(exc)[:300])
        write(rec)
        raise


def create(brief,mode,quality,length,images,audio,consent):
    if not consent:
        raise ValueError("Autorisez l'exécution locale et confirmez les droits sur les médias.")
    if not str(brief or "").strip() or len(brief)>5000:
        raise ValueError("Décrivez la mission (5000 caractères maximum).")
    length=int(length)
    spec=plan(mode,quality,length,len(images or []))
    key=uuid4().hex
    rec=dict(id=key,brief=brief,mode=mode,quality=quality,length=length,state="prepare",stages={},plan=spec)
    if mode in BLOCKED:
        rec["state"]="bloque";write(rec);return key
    if not images or len(images)>30:
        raise ValueError("Le pilote nécessite 1 à 30 images de confiance.")
    if mode==MODES[0] and not audio:
        raise ValueError("Importez la musique de la mission.")
    if mode==MODES[1] and audio:
        raise ValueError("Ce mode génère un instrumental classique local, sans chant.")
    rec["images"]=[pm.store(x) for x in images]
    rec["audio"]=pm.store(audio) if audio else None
    write(rec)
    return key


def execute(key):
    rec=read(key)
    if rec["state"] in ("bloque","a_valider","valide"):
        return rec
    if rec["state"]=="en_cours":
        raise ValueError("Mission interrompue ou déjà active ; utiliser Reprendre après vérification.")
    rec["state"]="en_cours";write(rec)
    started=time.monotonic()
    def once(name,fn):
        stage_rec=rec["stages"].get(name,{})
        if stage_rec.get("status")=="reussi":
            return stage_rec["result"]
        return stage(rec,name,fn)
    try:
        once("directeur",lambda:{"mode":rec["mode"],"brief":rec["brief"],"duration":rec["length"]})
        def resources():
            import hybride
            # Lightweight probe; no network.
            return {"gpu":hybride.devices(),"ffmpeg":bool(__import__("shutil").which("ffmpeg"))}
        once("ressources",resources)
        images=[pm.resolve_asset(k) for k in rec["images"]]
        def music():
            if rec["audio"]:
                return rec["audio"]
            # Actual local instrumental, not a neural song.
            path=c.composer("Kalimba",100,16,42)
            return pm.store(path)
        asset=once("musique",music)
        song=pm.resolve_asset(asset)
        total=rec["length"]
        def script():
            frame_count=total*25
            if frame_count<len(images):
                raise ValueError("Durée trop courte pour les plans.")
            raw=json.loads(regie.sync(images,4))
            for i,shot in enumerate(raw["shots"]):
                shot["length"]=(i+1)*frame_count//len(images)-i*frame_count//len(images)
                shot["move"]=("in","out","left","right")[i%4] if rec["quality"]!="Rapide" else "still"
                shot["effect"]="cut"
            return json.dumps(raw,ensure_ascii=False)
        raw=once("scenariste",script)
        def render():
            # The music track loops if shorter than requested; no extension beyond requested length.
            result,_=m.export(images,None,song,None,ratio=QUALITY[rec["quality"]][0],music_gain=100,frise=raw,
                              encoding_mode="Automatique GPU" if rec["quality"]=="Rapide" else "CPU")
            return result
        out=once("monteur",render)
        def check_video():
            data=json.loads(m.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",out]))
            v=next((s for s in data["streams"] if s["codec_type"]=="video"),None)
            if not v or abs(float(data["format"]["duration"])-total)>.15:
                raise ValueError("Durée ou flux vidéo non conforme.")
            if (v["width"],v["height"])!=m.FORMATS[QUALITY[rec["quality"]][0]]:
                raise ValueError("Résolution inattendue.")
            return {"resolution":[v["width"],v["height"]],"duree":float(data["format"]["duration"])}
        def check_audio():
            # Decode the full file, checking audio availability and actual RMS.
            import re
            import subprocess
            p=subprocess.run(["ffmpeg","-nostdin","-v","info","-i",out,"-map","0:a:0","-af","volumedetect","-vn","-f","null","-"],
                             capture_output=True,text=True,timeout=300)
            match=re.search(r"mean_volume:\s*(-?[\d.]+)\s*dB",p.stderr)
            if p.returncode or not match or float(match.group(1))<-55:
                raise ValueError("Piste audio absente ou pratiquement silencieuse.")
            return {"volume_moyen_db":float(match.group(1))}
        # Two independent validators operate on the actual output.
        # Checkpoints are committed on the main thread to avoid lost updates.
        def inspect():
            with ThreadPoolExecutor(max_workers=2) as pool:
                v=pool.submit(check_video)
                a=pool.submit(check_audio)
                return {"image":v.result(),"son":a.result(),"artistique":"non automatise",
                        "synchronisation_labiale":"non applicable"}
        try:
            once("controle_technique",inspect)
        except ValueError:
            # One bounded retry of the render; no false success if still defective.
            rec["stages"].pop("monteur",None)
            out=stage(rec,"monteur",render)
            stage(rec,"controle_technique",inspect)
        rec["state"]="a_valider";rec["output"]=out
        rec["elapsed"]=round(time.monotonic()-started,3)
        write(rec)
    except Exception as exc:
        rec["state"]="echec";rec["error"]=str(exc)[:300];write(rec)
    return rec


def resume(key,confirm):
    if not confirm:
        raise ValueError("Vérifiez qu'aucune autre exécution de cette mission n'est active.")
    rec=read(key)
    if rec["state"]=="en_cours":
        rec["state"]="echec";write(rec)
    return execute(key)


def validate(key):
    rec=read(key)
    if rec["state"]!="a_valider" or not Path(rec["output"]).is_file():
        raise ValueError("Aucun produit qualifié techniquement à valider.")
    rec["state"]="valide";write(rec)
    return rec
