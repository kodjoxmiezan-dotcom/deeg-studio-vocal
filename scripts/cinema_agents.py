"""Production de dialogues animés par profil ComfyUI audio/image local.
Les tâches et médias sont conservés pour éviter de recalculer les plans réussis.
"""
import json
import math
import time
from pathlib import Path
from uuid import uuid4
import creation as c
import comfy_studio as comfy
import dialogues_heritage as dialogue
import casting_heritage as cast
import voix_privee as voice
import heritage_voix as heritage
import montage as m
import regie
import transcription as t
import projets_montage as pm

def root():
    return c.OUT.parent/"missions-cinema"

def write(r):
    comfy.write_json(root()/(pm.checked(r["id"])+".json"),r)

def read(key):
    return json.loads((root()/(pm.checked(key)+".json")).read_text(encoding="utf8"))

def jobs():
    return [p.stem for p in sorted(root().glob("*.json"),key=lambda p:p.stat().st_mtime,reverse=True) if len(p.stem)==32 and all(x in "0123456789abcdef" for x in p.stem)]

def profiles():
    found=[]
    for name in comfy.profiles():
        try:
            x=comfy.profile(name)
            if x["kind"]=="video" and {"reference","audio_reference","prompt","duration"}<=set(x["bindings"]):
                found.append(name)
        except (ValueError,OSError,TypeError,KeyError):
            continue
    return found

def fingerprint(key):
    if key=="personnelle":
        return pm.digest(voice.preferred())
    if key=="personnelle-animation":
        return pm.digest(voice.preferred("animation"))
    if key.startswith("AF-"):
        import voix_afrique
        return pm.digest(voix_afrique.resolve(key)[1])
    return pm.digest(heritage.resolve(key)[1])

def create(brief,model,voices,portraits,profile,consent):
    if not consent:
        raise ValueError("Autorisation des voix et portraits requise.")
    if not 2<=len(voices or [])<=4 or len(voices)!=len(set(voices)) or len(voices)!=len(portraits or []):
        raise ValueError("Deux à quatre voix et portraits correspondants requis.")
    if {"personnelle","personnelle-animation"}<=set(voices):
        raise ValueError("Les deux styles personnels représentent une même personne.")
    if profile not in profiles() or comfy.profile(profile).get("purpose")=="dance":
        raise ValueError("Installez un profil vidéo image et audio compatible.")
    if not isinstance(brief,str) or not 1<=len(brief.strip())<=2000:
        raise ValueError("Décrivez le dialogue.")
    if not comfy.validate_profile(profile,"Local",True)["compatible_noeuds"]:
        raise ValueError("Des nœuds nécessaires au profil sont absents.")
    available={key for _,key in cast.choices()}
    if not set(voices)<=available:
        raise ValueError("Voix indisponible.")
    import voix_afrique
    speakers=[voix_afrique.resolve(k)[0]["speaker"] for k in voices if k.startswith("AF-")]
    if len(speakers)!=len(set(speakers)):
        raise ValueError("Les voix africaines doivent correspondre à des locuteurs distincts.")
    from PIL import Image
    for path in portraits:
        with Image.open(path) as im:
            if im.format not in ("PNG","JPEG","WEBP") or max(im.size)>4096:
                raise ValueError("Portrait PNG, JPEG ou WebP, 4096 pixels maximum.")
            im.verify()
    rec={"id":uuid4().hex,"brief":brief,"model":model,"voices":list(voices),
         "refs":[fingerprint(x) for x in voices],"portraits":[pm.store(x) for x in portraits],
         "profile":profile,"profile_sha":pm.digest(comfy.root()/"profils"/(profile+".json")),
         "state":"prepare","stages":{},"jobs":{}}
    write(rec)
    return rec["id"]

def create_scripted(brief,voices,portraits,profile,lines,consent):
    if not isinstance(lines,list) or not 2<=len(lines)<=12:
        raise ValueError("Deux à douze répliques validées requises.")
    for line in lines:
        if not isinstance(line,dict) or set(line)!={"speaker","text"} or type(line["speaker"]) is not int or not 0<=line["speaker"]<len(voices or []) or not isinstance(line["text"],str) or not 1<=len(line["text"].strip())<=500:
            raise ValueError("Réplique validée invalide.")
    key=create(brief,"",voices,portraits,profile,consent)
    r=read(key)
    r["scripted_lines"]=lines
    r["script_origin"]="fiche_pedagogique_validee"
    write(r)
    return key

def stage(r,key,fn):
    item=r["stages"].setdefault(key,{})
    if item.get("state")=="ok":
        return item["value"]
    started=time.monotonic()
    item["state"]="running";write(r)
    try:
        value=fn()
        item.update(state="ok",value=value,seconds=round(time.monotonic()-started,3))
        write(r)
        return value
    except Exception:
        item.update(state="interrupted",seconds=round(time.monotonic()-started,3))
        write(r)
        raise

class Pending(Exception):
    pass

def animate(r,i,image,audio,length):
    key=str(i)
    if key not in r["jobs"]:
        r["jobs"][key]={"state":"uncertain"};write(r)
        job=comfy.submit(r["profile"],"Local",
            "The same person in the reference portrait speaks naturally, looking toward the camera. Preserve identity and clothes. Stable camera.", "",42+i,
            math.ceil(length),True,image,audio_reference=audio)
        r["jobs"][key]={"id":job,"state":"submitted"};write(r)
    job=r["jobs"][key].get("id")
    if not job:
        raise ValueError("Soumission incertaine : vérifier la file ComfyUI, sans relance automatique.")
    deadline=time.monotonic()+90
    while True:
        message,files=comfy.collect(job,True)
        if files:
            if len(files)!=1:
                raise ValueError("Le profil doit produire un unique MP4.")
            return pm.store(files[0])
        if any(x in message for x in ("échoué","aucune sortie","incertaine")):
            raise ValueError(message)
        if time.monotonic()>=deadline:
            raise Pending("Animation en cours ; reprendre la mission sans nouvelle soumission.")
        time.sleep(2)

def probe(path,kind):
    data=json.loads(m.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(path)]))
    stream=next((s for s in data["streams"] if s["codec_type"]==kind),None)
    if not stream:
        raise ValueError("Flux "+kind+" absent.")
    length=float(stream.get("duration") or data["format"]["duration"])
    if not math.isfinite(length) or length<=0:
        raise ValueError("Durée de flux invalide.")
    return length

def check_clip(path,length):
    actual=probe(path,"video")
    if actual+.04<length:
        raise ValueError("Animation trop courte ; aucune image fixe ou répétition substituée.")
    # Decode all video frames; an FFprobe header alone is insufficient.
    m.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(path),"-map","0:v:0","-an","-f","null","-"])
    return {"video_seconds":actual,"required_seconds":length,"decode":"ok",
            "lip_sync":"non mesurée","identity":"non mesurée"}

def execute(key):
    r=read(key)
    if r["state"] in ("a_valider","valide"):
        return r
    if r["state"]=="en_cours":
        raise ValueError("Mission active ou interrompue ; vérifier avant reprise.")
    r["state"]="en_cours";r.pop("error",None);write(r)
    try:
        if [fingerprint(x) for x in r["voices"]]!=r["refs"]:
            raise ValueError("Une référence vocale a été retirée ou modifiée.")
        if pm.digest(comfy.root()/"profils"/(r["profile"]+".json"))!=r["profile_sha"]:
            raise ValueError("Le profil d'animation a changé.")
        lines=stage(r,"scenario",lambda:r["scripted_lines"] if "scripted_lines" in r else dialogue.script(r["brief"],r["model"],len(r["voices"])))
        tracks=[]
        for i,line in enumerate(lines):
            def speak():
                raw=cast.speak(r["voices"][line["speaker"]],line["text"],True)
                length=probe(raw,"audio")
                if length>30:
                    raise ValueError("Réplique supérieure à 30 secondes.")
                frames=math.ceil((length+.2)*25)
                target=c.destination("cinema-replique","wav")
                m.run(["ffmpeg","-nostdin","-v","error","-i",raw,"-af","apad","-t",str(frames/25),
                       "-ar","48000","-ac","1","-c:a","pcm_s16le",str(target)])
                return {"asset":pm.store(target),"frames":frames,"speech":length}
            tracks.append(stage(r,f"voix-{i}",speak))
        if sum(x["frames"] for x in tracks)>120*25:
            raise ValueError("Dialogue supérieur à deux minutes.")
        videos=[]
        for i,(line,track) in enumerate(zip(lines,tracks)):
            seconds=track["frames"]/25
            asset=stage(r,f"animation-{i}",lambda:animate(r,i,pm.resolve_asset(r["portraits"][line["speaker"]]),
                                                           pm.resolve_asset(track["asset"]),seconds))
            stage(r,f"controle-plan-{i}",lambda:check_clip(pm.resolve_asset(asset),seconds))
            videos.append(asset)
        def edit():
            clips=[pm.resolve_asset(x) for x in videos]
            timeline=json.loads(regie.sync(list(dict.fromkeys(clips)),4));timeline["shots"]=[]
            captions=[];cursor=0
            for i,(line,track,path) in enumerate(zip(lines,tracks,clips)):
                item=next(x for x in timeline["media"] if x["id"]==regie.ident(path))
                if item["frames"]<track["frames"]:
                    raise ValueError("Plan insuffisant en images.")
                shot=regie.fresh(item);shot.update(length=track["frames"],effect="cut",move="still")
                timeline["shots"].append(shot)
                captions.append(f"{i+1}\n{t.stamp(cursor*40)} --> {t.stamp(cursor*40+round(track['speech']*1000))}\n{line['text']}")
                cursor+=track["frames"]
            import tempfile,shutil
            with tempfile.TemporaryDirectory() as folder:
                folder=Path(folder);names=[]
                for i,track in enumerate(tracks):
                    name=f"line-{i}.wav"
                    shutil.copyfile(pm.resolve_asset(track["asset"]),folder/name)
                    names.append("file "+name)
                (folder/"list.txt").write_text("\n".join(names)+"\n",encoding="ascii")
                mix=c.destination("cinema-dialogues","wav")
                m.run(["ffmpeg","-v","error","-f","concat","-safe","1","-i","list.txt","-c","copy",str(mix)],folder)
            srt=c.destination("cinema-dialogues","srt")
            srt.write_text("\n\n".join(captions)+"\n",encoding="utf8")
            out,_=m.export(clips,str(mix),None,str(srt),frise=json.dumps(timeline),clip_gain=0)
            return {"video":out,"audio":str(mix),"srt":str(srt),"seconds":cursor/25}
        out=stage(r,"montage",edit)
        def final_check():
            video=check_clip(out["video"],out["seconds"])
            audio=probe(out["video"],"audio")
            if abs(audio-out["seconds"])>.15 or abs(video["video_seconds"]-out["seconds"])>.15:
                raise ValueError("Décalage de durée audio/vidéo.")
            return {"video":video,"audio_seconds":audio,"note":"Durées compatibles ; synchronisation labiale réelle non mesurée."}
        stage(r,"controle-final",final_check)
        r["state"]="a_valider";r["output"]=out
    except Pending as exc:
        r["state"]="attente";r["error"]=str(exc)
    except Exception as exc:
        r["state"]="echec";r["error"]=str(exc)[:400]
    write(r)
    return r

def resume(key,confirmed):
    if not confirmed:
        raise ValueError("Vérifiez qu'aucune exécution n'est active.")
    r=read(key)
    if r["state"] in ("a_valider","valide"):
        return r
    r["resumptions"]=r.get("resumptions",0)+1
    if r["state"]=="en_cours":
        r["state"]="echec"
    write(r)
    return execute(key)

def validate(key):
    r=read(key)
    if r["state"]!="a_valider" or not Path(r["output"]["video"]).is_file():
        raise ValueError("Aucun film à valider.")
    r["state"]="valide";write(r)
    return r
