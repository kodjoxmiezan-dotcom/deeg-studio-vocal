"""Montage musical local : attaques acoustiques ou partition Mondo importée.
Aucun moteur hébergé, pas de lancement de Mondo ni de génération d'images.
"""
import json
import math
import subprocess
import tempfile
from pathlib import Path
import numpy as np
import creation as c
import montage as m
import cinema_agents as cinema
import comfy_studio as storage
import projets_montage as pm

FPS=25
MAX_SECONDS=120
MAX_BYTES=256*1024**2

def media(path,extensions):
    p=Path(path).resolve(strict=True)
    if not p.is_file() or p.suffix.lower() not in extensions or not 0<p.stat().st_size<=MAX_BYTES:
        raise ValueError("Média local non conforme (256 Mio maximum).")
    return p

def audio_frames(path):
    path=media(path,(".wav",".mp3",".flac",".m4a",".aac",".ogg"))
    raw=subprocess.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe",
        "-i",str(path),"-t","121","-vn","-ac","1","-ar","16000","-f","f32le","-"],
        capture_output=True,check=True,timeout=120).stdout
    x=np.frombuffer(raw,dtype="<f4")
    if not 5*16000<=len(x)<=MAX_SECONDS*16000 or not np.isfinite(x).all():
        raise ValueError("Musique lisible de 5 à 120 secondes requise.")
    return x,int(len(x)*FPS/16000)

def attacks(x):
    # Positive energy changes in 20 ms blocks. Not a meter/downbeat or chorus detector.
    n=len(x)//320
    rms=np.sqrt(np.mean(x[:n*320].reshape(n,320).astype(np.float64)**2,axis=1))
    flux=np.maximum(0,np.diff(rms,prepend=0))
    threshold=max(.003,float(np.median(flux)+3*np.median(np.abs(flux-np.median(flux)))))
    peaks=[]
    for i in range(1,len(flux)-1):
        if flux[i]>=threshold and flux[i]>flux[i-1] and flux[i]>=flux[i+1]:
            if peaks and i-peaks[-1][0]<10:
                if flux[i]>peaks[-1][1]:peaks[-1]=(i,float(flux[i]))
            else:peaks.append((i,float(flux[i])))
    return sorted({round(i*.02*FPS) for i,_ in peaks})

def mondo_candidates(path,frames):
    p=Path(path)
    if not p.is_file() or p.stat().st_size>2*1024**2:raise ValueError("Partition JSON de 2 Mio maximum.")
    x=json.loads(p.read_text(encoding="utf8"))
    if not isinstance(x,dict) or not isinstance(x.get("beats"),list):raise ValueError("Partition Mondo invalide.")
    offset=float(x["offset"]);end=float(x["song_end"])
    if not math.isfinite(offset) or offset<0 or not math.isfinite(end) or abs(end-offset-frames/FPS)>.12:
        raise ValueError("La durée de la partition ne correspond pas à cette musique.")
    if len(x["beats"])>2000:raise ValueError("Partition trop grande.")
    found=[]
    for beat in x["beats"]:
        t=float(beat["time"])-offset
        if not math.isfinite(t) or t<-.05 or t>frames/FPS+.05:raise ValueError("Battement hors musique.")
        found.append(round(t*FPS))
    if found!=sorted(found):raise ValueError("Battements non ordonnés.")
    return sorted(set(found)),{"source":"partition Mondo importee","offset":offset,"tempo_bpm":x.get("tempo_bpm"),
        "note":"Correspondance de durée uniquement ; vérifier que la partition provient exactement de la même chanson."}

def analyze(audio,count,score=None):
    x,frames=audio_frames(audio)
    if type(count)is not int or not 2<=count<=12 or frames<count*FPS:
        raise ValueError("Deux à douze plans, au moins une seconde par plan.")
    if score:candidates,info=mondo_candidates(score,frames)
    else:candidates=attacks(x);info={"source":"attaques acoustiques locales","note":"Repères indicatifs, pas de détection garantie du tempo ou des refrains."}
    cuts=[0];origins=[]
    for i in range(1,count):
        ideal=round(i*frames/count)
        low=cuts[-1]+FPS;high=frames-(count-i)*FPS
        allowed=[k for k in candidates if low<=k<=high and abs(k-ideal)<=FPS]
        k=min(allowed,key=lambda p:abs(p-ideal)) if allowed else max(low,min(high,ideal))
        cuts.append(k);origins.append("repere musical" if allowed else "espacement regulier")
    cuts.append(frames)
    return {"fps":FPS,"frames":frames,"music_sha256":pm.digest(audio),"source":info,
        "repères":len(candidates),"plans":[{"index":i,"start_frame":a,"frames":b-a,
        "start_seconds":a/FPS,"duration_seconds":(b-a)/FPS,
        "cut":"debut" if i==0 else origins[i-1]} for i,(a,b) in enumerate(zip(cuts,cuts[1:]))]}

def assemble(audio,clips,score,ratio,consent):
    if consent is not True:raise ValueError("Autorisez le montage de ces médias.")
    if not isinstance(clips,list) or not 2<=len(clips)<=12:raise ValueError("Deux à douze vidéos en ordre de montage.")
    audio=media(audio,(".wav",".mp3",".flac",".m4a",".aac",".ogg"))
    clips=[media(p,(".mp4",".mov",".webm",".mkv")) for p in clips]
    plan=analyze(audio,len(clips),score)
    if ratio not in m.FORMATS:raise ValueError("Format inconnu.")
    w,h=m.FORMATS[ratio]
    # Limit this pilot to 720p output; portrait maintains 9:16.
    w,h={"Paysage 16:9":(1280,720),"Portrait 9:16":(720,1280),"Carré 1:1":(720,720)}[ratio]
    target=c.destination("clip-rythmique","mp4")
    try:
        with tempfile.TemporaryDirectory(prefix="eboule-rythme-") as tmp:
            folder=Path(tmp);names=[]
            for i,(source,shot) in enumerate(zip(clips,plan["plans"])):
                length=shot["duration_seconds"]
                cinema.check_clip(str(source),length)
                name=f"plan-{i}.mp4"
                m.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe","-i",str(source),
                    "-map","0:v:0","-an","-vf",f"fps=25,scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1",
                    "-frames:v",str(shot["frames"]),"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(folder/name)])
                if abs(cinema.probe(folder/name,"video")-length)>.02:raise ValueError("Plan trop court après normalisation.")
                shot["source_sha256"]=pm.digest(source);names.append("file "+name)
            (folder/"list.txt").write_text("\n".join(names)+"\n",encoding="ascii")
            if pm.digest(audio)!=plan["music_sha256"]:raise ValueError("Musique modifiée pendant le montage.")
            total=plan["frames"]/FPS
            m.run(["ffmpeg","-nostdin","-v","error","-f","concat","-safe","1","-i","list.txt",
                "-protocol_whitelist","file,pipe","-i",str(audio),"-map","0:v:0","-map","1:a:0",
                "-c:v","copy","-c:a","aac","-b:a","192k","-t",str(total),"-movflags","+faststart",str(target)],folder)
        v=cinema.probe(target,"video");a=cinema.probe(target,"audio")
        if abs(v-total)>.06 or abs(a-total)>.12:raise ValueError("Durée finale non conforme.")
        cinema.check_clip(target,total)
        plan.update(output_sha256=pm.digest(target),video_seconds=v,audio_seconds=a,
            qualification="technique uniquement",rythme_des_mouvements="non mesure",identite_et_tenues="validation visuelle requise")
        report=c.destination("clip-rythmique","json");storage.write_json(report,plan)
        return str(target),plan,str(report)
    except BaseException:
        target.unlink(missing_ok=True);raise
