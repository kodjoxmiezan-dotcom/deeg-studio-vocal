"""Montage pédagogique local : plans parlés validés, plans d'activité importés,
et tableau illustré explicitement choisi. Aucun faux rendu neuronal.
"""
import json
import math
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw
import creation as c
import montage as m
import cinema_agents as cinema
import scenarisation_pedagogique as s
import projets_montage as pm
import comfy_studio as storage
import transcription as t

FPS=25
W,H=1280,720
MAX_FRAMES=300*FPS

def wrap(value,font,width):
    rows=[]
    for paragraph in value.splitlines():
        line=""
        for word in paragraph.split():
            if font.getlength(word)>width:raise ValueError("Mot trop long pour le tableau.")
            candidate=(line+" "+word).strip()
            if line and font.getlength(candidate)>width:
                rows.append(line);line=word
            else:line=candidate
        rows.append(line)
    return rows

def board_image(title,body,visible_lines=None):
    title=title[:100]
    font=c.police(38);rows=wrap(body,font,1100)
    for size in range(38,23,-2):
        font=c.police(size);rows=wrap(body,font,1100)
        if len(rows)*(size+13)<=455:break
    else:raise ValueError("Texte trop dense pour une seule ardoise ; scinder la fiche.")
    im=Image.new("RGB",(W,H),"#153a36");d=ImageDraw.Draw(im)
    d.rounded_rectangle((30,30,W-30,H-30),radius=20,fill="#102f2d",outline="#b89459",width=4)
    d.text((70,62),"ÉBOULÉ CLASSE IA  ·  TABLEAU PÉDAGOGIQUE",font=c.police(24),fill="#e7c18b")
    for i,line in enumerate(wrap(title,c.police(30),1100)):
        d.text((70,111+i*36),line,font=c.police(30),fill="#f7e7d1")
    d.line((70,192,1210,192),fill="#b89459",width=2)
    for i,line in enumerate(rows[:visible_lines] if visible_lines is not None else rows):
        d.text((70,220+i*(size+13)),line,font=font,fill="#f6f4e9")
    return im,rows

def render_board(folder,title,body,frames,target):
    """Reveal lines progressively, then hold the complete text. No simulated handwriting."""
    _,rows=board_image(title,body)
    count=max(1,len(rows));intro=min(frames//2,max(0,(count-1)*12))
    cuts=[round(i*intro/count) for i in range(count)]+[frames]
    names=[]
    for i in range(count):
        n=cuts[i+1]-cuts[i]
        if n<=0:continue
        image=folder/f"board-{i}.png";board_image(title,body,i+1)[0].save(image)
        clip=folder/f"board-{i}.mp4"
        m.run(["ffmpeg","-nostdin","-v","error","-loop","1","-framerate","25","-i",str(image),
               "-an","-frames:v",str(n),
               "-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(clip)])
        names.append("file "+clip.name)
    (folder/"board-list.txt").write_text("\n".join(names)+"\n",encoding="ascii")
    m.run(["ffmpeg","-nostdin","-v","error","-f","concat","-safe","1","-i","board-list.txt","-c","copy",str(target)],folder)

def normalize(video,audio,frames,target):
    cinema.check_clip(video,frames/FPS)
    m.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe","-i",str(video),
        "-map","0:v:0","-an","-vf",f"fps=25,scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1",
        "-frames:v",str(frames),"-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p",str(target)])

def audio_part(audio,frames,target,ambient_db=None):
    args=["ffmpeg","-nostdin","-v","error"]
    if audio:
        if ambient_db is not None:args+=["-stream_loop","-1"]
        args+=["-protocol_whitelist","file,pipe","-i",str(audio)]
    else:args+=["-f","lavfi","-i","anullsrc=r=48000:cl=mono"]
    m.run(args+["-map","0:a:0","-af",f"volume={ambient_db}dB,apad" if ambient_db is not None else "apad","-t",str(frames/FPS),"-ar","48000","-ac","1","-c:a","pcm_s16le",str(target)])

def phase_shots(key,path,phase):
    x=s.read_storyboard(key,path)
    if type(phase) not in (float,int) or int(phase)!=phase:raise ValueError("Phase entière requise.")
    shots=[v for v in x["shots"] if v["phase"]==int(phase)]
    if not shots:raise ValueError("Phase absente.")
    return x,shots

def assemble(key,path,phase,job,activity_clips,illustrated,consent,ambience=None,ambient_db=-30):
    if consent is not True:raise ValueError("Autorisation de montage requise.")
    x,shots=phase_shots(key,path,phase)
    r=cinema.read(job)
    if r.get("state")!="valide" or r.get("scripted_lines")!=s.spoken_batch(key,path,phase):
        raise ValueError("Lot cinéma validé correspondant exactement à cette phase requis.")
    actions=[v for v in shots if v["kind"]!="parole"]
    clips=activity_clips or []
    if illustrated:
        if clips:raise ValueError("Choisissez soit les plans d'activité filmés, soit le mode illustré.")
    elif len(clips)!=len(actions):raise ValueError("Un plan vidéo par activité, dans l'ordre du storyboard, est requis.")
    if sum(v["frames"] for v in shots)>MAX_FRAMES:raise ValueError("Phase limitée à cinq minutes.")
    ambient_hash=None
    if ambience:
        if illustrated:raise ValueError("Ambiance réservée aux plans filmés.")
        ambience=Path(ambience).resolve(strict=True)
        if ambience.suffix.lower() not in (".wav",".mp3",".flac",".m4a") or not 0<ambience.stat().st_size<=64*1024**2:raise ValueError("Fichier d’ambiance non conforme.")
        if not -40<=float(ambient_db)<=-20 or not 1<=cinema.probe(ambience,"audio")<=300:raise ValueError("Ambiance de 1 à 300 s et niveau de -40 à -20 dB requis.")
        ambient_db=float(ambient_db);ambient_hash=pm.digest(ambience)
    output=c.destination("capsule-phase","mp4")
    cursor=0;spoken=0;action=0;records=[];captions=[]
    last_question=""
    try:
        with tempfile.TemporaryDirectory(prefix="eboule-classe-") as tmp:
            folder=Path(tmp);names=[];sounds=[]
            for v in shots:
                target=folder/f"plan-{v['id']}.mp4";n=v["frames"];src_hash=None;audio=None
                if v["kind"]=="parole":
                    track=r["stages"][f"voix-{spoken}"]["value"]
                    video=pm.resolve_asset(r["stages"][f"animation-{spoken}"]["value"])
                    audio=pm.resolve_asset(track["asset"]);n=track["frames"]
                    normalize(video,audio,n,target);src_hash=pm.digest(video)
                    captions.append(f"{len(captions)+1}\n{t.stamp(cursor*40)} --> {t.stamp(cursor*40+round(track['speech']*1000))}\n{v['texte']}")
                    last_question=v["texte"];spoken+=1;mode="dialogue_cinema_valide"
                elif illustrated:
                    sub=folder/f"board-dir-{v['id']}";sub.mkdir()
                    body=v["texte"] or last_question
                    render_board(sub,v["action"],body,n,target);mode="tableau_illustre"
                    action+=1
                else:
                    video=Path(clips[action]).resolve(strict=True)
                    if video.suffix.lower() not in (".mp4",".mov",".mkv",".webm") or not 0<video.stat().st_size<=256*1024**2:raise ValueError("Plan d'activité non conforme.")
                    normalize(video,None,n,target);src_hash=pm.digest(video);mode="activite_importee";action+=1
                if abs(cinema.probe(target,"video")-n/FPS)>.04:raise ValueError("Durée de plan non conforme.")
                wav=folder/f"audio-{v['id']}.wav";audio_part(ambience if mode=="activite_importee" and ambience else audio,n,wav,ambient_db if mode=="activite_importee" and ambience else None);sounds.append("file "+wav.name)
                records.append({"id":v["id"],"kind":v["kind"],"mode":mode,"start_frame":cursor,"frames":n,"source_sha256":src_hash})
                cursor+=n
                if cursor>MAX_FRAMES:raise ValueError("Durée effective supérieure à cinq minutes.")
                names.append("file "+target.name)
            (folder/"list.txt").write_text("\n".join(names)+"\n",encoding="ascii")
            (folder/"audio-list.txt").write_text("\n".join(sounds)+"\n",encoding="ascii")
            m.run(["ffmpeg","-nostdin","-v","error","-f","concat","-safe","1","-i","list.txt","-f","concat","-safe","1","-i","audio-list.txt","-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-movflags","+faststart",str(output)],folder)
        cinema.check_clip(output,cursor/FPS)
        if abs(cinema.probe(output,"video")-cursor/FPS)>.15 or abs(cinema.probe(output,"audio")-cursor/FPS)>.3:
            raise ValueError("Durée finale non conforme.")
        caption_file=c.destination("capsule-phase","srt");caption_file.write_text("\n\n".join(captions)+"\n",encoding="utf8")
        if ambience and pm.digest(ambience)!=ambient_hash:raise ValueError("Ambiance modifiée pendant le montage.")
        report={"ambience": {"sha256":ambient_hash,"gain_db":ambient_db,"plans":"activites_importees"} if ambience else None,"project":key,"fiche_sha256":x["fiche_sha256"],"storyboard_sha256":pm.digest(path),"phase":int(phase),
                "cinema_job":job,"seconds":cursor/FPS,"plans":records,"output_sha256":pm.digest(output),
                "state":"a_valider","note":"Contrôle technique uniquement. Continuité, synchronisation labiale et qualité pédagogique à examiner. Les plans illustrés ne représentent pas des élèves filmés."}
        evidence=c.destination("capsule-phase","json");storage.write_json(evidence,report)
        return str(output),str(caption_file),report,str(evidence)
    except BaseException:
        output.unlink(missing_ok=True);raise

def preview_board(key,path,phase,consent):
    if consent is not True:raise ValueError("Autorisation requise.")
    _,shots=phase_shots(key,path,phase)
    shot=next(v for v in shots if v["kind"]=="notes")
    n=min(30*FPS,shot["frames"])
    target=c.destination("tableau-pedagogique","mp4")
    with tempfile.TemporaryDirectory(prefix="eboule-tableau-") as tmp:
        render_board(Path(tmp),"Trace écrite",shot["texte"],n,target)
    cinema.check_clip(target,n/FPS)
    return str(target)
