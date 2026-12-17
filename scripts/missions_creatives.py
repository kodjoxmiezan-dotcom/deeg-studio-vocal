"""Agent créatif : Ollama -> images -> musique -> animation optionnelle -> MP4.
Tous les moteurs sont locaux et choisis dans un registre explicite.
"""
import json
import math
import time
from pathlib import Path
from uuid import uuid4
import creation as c
import montage as m
import regie
import projets_montage as pm
import comfy_studio as comfy
import planificateur_ia as planner
import directeur_missions as director
import ace_music_local as ace
import chant_personnel as personal
import retouches_locales as retouches
import controle_paroles as paroles
import pool_calcul as pool
import autocorrection as auto

STRATEGIES={"Express":2,"Équilibre":4,"Qualité":6}
CAPS={"image":"image","music":"audio","animation":"video"}


def root():
    return c.OUT.parent/"missions-creatives"


def write(rec):
    comfy.write_json(root()/(pm.checked(rec["id"])+".json"),rec)


def read(key):
    return json.loads((root()/(pm.checked(key)+".json")).read_text(encoding="utf8"))


def list_missions():
    return [p.stem for p in sorted(root().glob("*.json"),key=lambda p:p.stat().st_mtime,reverse=True)]


def profile_choices(cap):
    if cap not in CAPS:
        raise ValueError("Compétence inconnue.")
    names=[]
    for name in comfy.profiles():
        try:
            x=comfy.profile(name)
            required={"image":{"prompt"},"music":{"prompt","lyrics","duration"},
                      "animation":{"reference","prompt","duration"}}[cap]
            if (x["kind"]==CAPS[cap] and required<=set(x["bindings"])
                    and "audio_reference" not in x["bindings"]
                    and (cap=="animation" or "reference" not in x["bindings"])):
                names.append(name)
        except (OSError,ValueError,KeyError,TypeError):
            continue
    return names


def music_choices():
    return [ace.NAME,*profile_choices("music")]


def count_scenes(strategy,duration):
    if strategy not in STRATEGIES or not 5<=int(duration)<=120:
        raise ValueError("Choisissez une stratégie et une durée entre 5 et 120 s.")
    return min(int(duration),STRATEGIES[strategy])


def estimate(strategy,duration,image,music,video,model=None,chant=None,personal_voice=False, asr=None,critic_model=None,auto_repair=False):
    n=count_scenes(strategy,duration)
    spec={"image":image,"music":music,"video":video}
    values=[]
    for key in list_missions()[:100]:
        try:
            r=read(key)
            if (r.get("state") in ("a_valider","valide") and r.get("spec")==spec
                    and r.get("strategy")==strategy and r.get("model")==model
                    and r.get("chant")==chant and bool(r.get("voice_digest"))==bool(personal_voice) and (r.get("asr") or None)==(asr or None) and r.get("duration")==int(duration) and r.get("elapsed",0)>0):
                values.append(r["elapsed"])
        except (ValueError,OSError,KeyError,TypeError):
            continue
    return {"plans":n,"generations_image":n,"generations_musique":1,
            "generations_video":n if video else 0,"corrections_max":2 if auto_repair and video and critic_model else 0,"critique_visuelle":bool(critic_model),"conversion_vocale":bool(personal_voice),"ordre":"Images réparties sur les GPU privés, puis autres étapes locales" if image=="Pool GPU privé" else "GPU séquentiel (VRAM partagée), montage final",
            "cout_api":"0 ; aucun appel API commercial",
            "delai_secondes":[round(min(values)*.8,1),round(max(values)*1.5,1)] if values else None,
            "mesures":len(values),"note":"Fourchette indicative de missions comparables ; sinon calibration nécessaire."}


def create(brief,model,strategy,duration,chant,image,music,video,consent,personal_voice=False, asr=None, critic_model=None, auto_repair=False):
    if not consent:
        raise ValueError("Confirmez les profils locaux de confiance et les droits sur le contenu.")
    duration=int(duration)
    n=count_scenes(strategy,duration)
    if image not in ("SD-Turbo local","Pool GPU privé") and image not in profile_choices("image"):
        raise ValueError("Profil image local indisponible.")
    if music not in music_choices():
        raise ValueError("Installez et choisissez un profil musical local.")
    if video and video not in profile_choices("animation"):
        raise ValueError("Profil image→vidéo local incompatible.")
    if music!=ace.NAME and chant and "lyrics" not in comfy.profile(music)["bindings"]:
        raise ValueError("Ce profil musical n'accepte pas de paroles.")
    if music!=ace.NAME and "duration" not in comfy.profile(music)["bindings"]:
        raise ValueError("Choisissez un profil musical acceptant la durée.")
    if not isinstance(brief,str) or not 1<=len(brief.strip())<=5000:
        raise ValueError("Décrivez la mission.")
    if personal_voice:
        if not chant:
            raise ValueError("La voix personnelle nécessite une chanson avec paroles.")
        personal.preflight()
    if music==ace.NAME and ace.health()["readiness"]!="ready":
        raise ValueError("ACE Music local indisponible.")
    if asr:
        if not chant:
            raise ValueError("Le contrôle des paroles exige une chanson.")
        paroles.t.model_path(asr)
    if auto_repair and (not critic_model or not video or image=="Pool GPU privé"):
        raise ValueError("Correction automatique : critique local et animation locale requis.")
    if critic_model and critic_model not in planner.models():
        raise ValueError("Modèle critique local non installé.")
    rec={"quality":{"model":critic_model or "", "repair":bool(auto_repair)},"asr":asr or None,"voice_digest":personal.voice_digest() if personal_voice else None,"id":uuid4().hex,"brief":brief,"model":model,"strategy":strategy,"duration":duration,
         "chant":bool(chant),"spec":{"image":image,"music":music,"video":video},
         "count":n,"state":"prepare","stages":{},"jobs":{},"elapsed":0}
    write(rec)
    return rec["id"]


def stage(rec,name,fn):
    item=rec["stages"].setdefault(name,{})
    if item.get("status")=="reussi":
        return item["value"]
    item["status"]="en_cours";write(rec)
    t=time.monotonic()
    try:
        val=fn()
        item.update(status="reussi",value=val,seconds=round(time.monotonic()-t,3))
        write(rec)
        return val
    except Exception as exc:
        item.update(status="echec",error=str(exc)[:300],seconds=round(time.monotonic()-t,3))
        write(rec)
        raise


class Pending(Exception):
    pass


def generate(rec,name,profile,prompt,lyrics,seed,duration,reference=None):
    # Persist a guard BEFORE submission: no duplicate if transmission is uncertain.
    jobs=rec["jobs"]
    if name not in jobs:
        jobs[name]={"state":"soumission_incertaine"};write(rec)
        key=comfy.submit(profile,"Local",prompt,lyrics,seed,duration,True,reference)
        jobs[name]={"state":"soumis","id":key};write(rec)
    if not jobs[name].get("id"):
        raise ValueError("Soumission incertaine : vérifier la file ComfyUI ; aucun nouvel envoi automatique.")
    key=jobs[name]["id"]
    deadline=time.monotonic()+120
    while True:
        msg,files=comfy.collect(key,True)
        if files:
            return pm.store(files[0])
        if "échoué" in msg or "aucune sortie" in msg or "incertaine" in msg:
            raise ValueError(msg)
        if time.monotonic()>=deadline:
            raise Pending("Calcul en cours. Reprendre la mission pour consulter la même tâche.")
        time.sleep(2)


def generate_ace(rec,style,lyrics,duration):
    jobs=rec["jobs"]
    name="ace-music"
    if name not in jobs:
        jobs[name]={"state":"soumission_incertaine"};write(rec)
        key=ace.submit(style,lyrics,duration,42)
        jobs[name]={"state":"soumis","id":key};write(rec)
    key=jobs[name].get("id")
    if not key:
        raise ValueError("Soumission ACE incertaine : aucun nouvel envoi automatique.")
    deadline=time.monotonic()+120
    while True:
        result=ace.collect(key)
        if result:
            return pm.store(result)
        if time.monotonic()>=deadline:
            raise Pending("ACE Music en cours ; reprendre la même session.")
        time.sleep(2)


def execute(key):
    rec=read(key)
    if rec["state"] in ("a_valider","valide"):
        return rec
    if rec["state"]=="en_cours":
        raise ValueError("Mission active ou interrompue. Vérifiez son état avant reprise.")
    rec["state"]="en_cours";rec.pop("error",None);write(rec)
    t=time.monotonic()
    spec=rec["spec"];n=rec["count"];total=rec["duration"]
    try:
        reviewed=stage(rec,"scenariste_et_critique",lambda:planner.reviewed_plan(rec["brief"],rec["model"],n,total,rec["chant"]))
        plan=reviewed["plan"]
        # Sequential GPU tasks avoid overcommitting VRAM.
        assets=[]
        if spec["image"]=="Pool GPU privé":
            def distribute():
                key="pool-images"
                if key in rec["jobs"]:
                    raise ValueError("Lot distant déjà soumis ou incertain ; aucune nouvelle soumission automatique.")
                rec["jobs"][key]={"state":"uncertain"};write(rec)
                rows=pool.batch([(plan["continuity"]+" "+s["image"])[:500] for s in plan["scenes"]],42,True)
                rec["jobs"][key]={"state":"returned","results":rows};write(rec)
                if any("file" not in r for r in rows):
                    raise ValueError("Lot partiel ; les images réussies restent disponibles, aucun renvoi automatique.")
                return [pm.store(r["file"]) for r in rows]
            assets=stage(rec,"graphistes_distants",distribute)
        for i,scene in enumerate(plan["scenes"] if spec["image"]!="Pool GPU privé" else []):
            prompt=(plan["continuity"]+" "+scene["image"])[:2000]
            def image():
                if spec["image"]=="SD-Turbo local":
                    return pm.store(c.illustrer(prompt,42+i,"Automatique local"))
                return generate(rec,f"image-{i}",spec["image"],prompt,"",42+i,1)
            assets.append(stage(rec,f"graphiste-{i}",image))
        song=stage(rec,"compositeur",lambda:generate_ace(rec,plan["style"],plan["lyrics"],total)
                    if spec["music"]==ace.NAME else generate(rec,"music",spec["music"],
                    plan["style"],plan["lyrics"],42,total))
        if rec.get("voice_digest"):
            if personal.voice_digest()!=rec["voice_digest"]:
                raise ValueError("Voix préférentielle retirée ou modifiée ; conversion suspendue.")
            stems=stage(rec,"separation_vocale",lambda:[pm.store(x) for x in retouches.separate(pm.resolve_asset(song))])
            vocal=pm.resolve_asset(stems[0])
            converted=stage(rec,"conversion_chantee",lambda:pm.store(personal.convert(vocal,rec["voice_digest"],
                                {"Express":15,"Équilibre":25,"Qualité":35}[rec["strategy"]])))
            song=stage(rec,"mixage_personnel",lambda:pm.store(personal.remix(
                pm.resolve_asset(converted),pm.resolve_asset(stems[1]),personal.duration(vocal))))
        if rec.get("asr"):
            stage(rec,"controle_paroles",lambda:paroles.review(pm.resolve_asset(converted if rec.get("voice_digest") else song),plan["lyrics"],rec["asr"]))
        reference_images=list(assets)
        if spec["video"]:
            clips=[]
            for i,(scene,asset) in enumerate(zip(plan["scenes"],assets)):
                frames=(i+1)*total*25//n-i*total*25//n
                secs=math.ceil(frames/25)
                clips.append(stage(rec,f"animateur-{i}",lambda:generate(
                    rec,f"video-{i}",spec["video"],scene["motion"],"",100+i,secs,
                    pm.resolve_asset(asset))))
            assets=clips
        paths=[pm.resolve_asset(x) for x in assets]
        song=pm.resolve_asset(song)
        if rec["chant"] and m.duration(song)<total-.15:
            raise ValueError("La chanson est trop courte pour la mission ; aucune répétition automatique du chant.")
        def edit():
            raw=json.loads(regie.sync(list(dict.fromkeys(paths)),4))
            media={s["id"]:s for s in raw["media"]}
            shots=[]
            for i,path in enumerate(paths):
                frames=(i+1)*total*25//n-i*total*25//n
                item=media[regie.ident(path)]
                if item["frames"] and item["frames"]<frames:
                    raise ValueError("Un plan animé est trop court ; aucune image fixe de remplacement implicite.")
                shot=regie.fresh(item);shot["length"]=frames
                if not item["frames"] and rec["strategy"]!="Express":
                    shot["move"]=("in","out","left","right")[i%4]
                shots.append(shot)
            raw["shots"]=shots
            out,_=m.export(paths,None,song,None,ratio="Paysage 16:9",music_gain=100,
                           frise=json.dumps(raw),clip_gain=0,
                           encoding_mode="Automatique GPU" if rec["strategy"]=="Express" else "CPU")
            return out
        out=stage(rec,"monteur",edit)
        def qualify():
            import subprocess,re
            info=json.loads(m.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",out]))
            v=next((s for s in info["streams"] if s["codec_type"]=="video"),None)
            if not v or abs(float(info["format"]["duration"])-total)>.15:
                raise ValueError("Durée ou vidéo non conforme.")
            if (v["width"],v["height"])!=m.FORMATS["Paysage 16:9"]:
                raise ValueError("Résolution non conforme.")
            a=subprocess.run(["ffmpeg","-nostdin","-v","info","-i",out,"-map","0:a:0",
                            "-af","volumedetect","-vn","-f","null","-"],capture_output=True,text=True,timeout=300)
            level=re.search(r"mean_volume:\s*(-?[\d.]+)\s*dB",a.stderr)
            if a.returncode or not level or float(level.group(1))<-55:
                raise ValueError("Son absent ou trop faible.")
            return {"duree":float(info["format"]["duration"]),"volume_db":float(level.group(1)),
                    "artistique":"non qualifie","identite":"non qualifie","lipsync":"non qualifie",
                    "paroles_effectives":"indicateur lexical séparé" if rec.get("asr") else "non verifiees"}
        try:
            stage(rec,"controle_technique",qualify)
        except ValueError:
            # Retry only the cheap local render, never another neural generation.
            rec["stages"].pop("monteur",None)
            out=stage(rec,"monteur",edit)
            stage(rec,"controle_technique",qualify)
        out=auto.review(rec,plan,reference_images,assets,out,stage,generate)
        rec["state"]="a_valider";rec["output"]=out
    except Pending as exc:
        rec["state"]="attente";rec["error"]=str(exc)
    except Exception as exc:
        rec["state"]="echec";rec["error"]=str(exc)[:500]
    rec["elapsed"]+=round(time.monotonic()-t,3);write(rec)
    return rec


def resume(key,confirm):
    if not confirm:
        raise ValueError("Confirmez qu'aucune autre exécution n'est active.")
    r=read(key)
    if r["state"]=="en_cours":
        r["state"]="echec";write(r)
    return execute(key)


def validate(key):
    r=read(key)
    if r["state"]!="a_valider" or not Path(r["output"]).is_file():
        raise ValueError("Aucun produit techniquement contrôlé à valider.")
    summary=r.get("quality_summary")
    if summary and pm.digest(r["output"])!=summary["proposed_sha256"]:
        raise ValueError("La version proposée a été modifiée depuis son contrôle.")
    r["state"]="valide";write(r)
    return r
