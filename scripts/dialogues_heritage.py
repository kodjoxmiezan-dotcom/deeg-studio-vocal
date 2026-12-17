"""Premier dialogue multi-voix : scénario structuré, portraits, pistes et SRT.
Aucun chemin, commande ni identifiant de voix généré librement par le modèle.
"""
import json
import math
import tempfile
from pathlib import Path
import creation as c
import montage as m
import regie
import transcription as t
import planificateur_ia as planner
import casting_heritage as cast
import projets_montage as pm

def script(brief,model,n):
    if model not in planner.models() or not isinstance(brief,str) or not 1<=len(brief.strip())<=2000:
        raise ValueError("Brief et modèle local requis.")
    schema={"type":"object","additionalProperties":False,"required":["lines"],"properties":{
        "lines":{"type":"array","minItems":2,"maxItems":12,"items":{"type":"object",
          "additionalProperties":False,"required":["speaker","text"],"properties":{
          "speaker":{"type":"integer","minimum":0,"maximum":n-1},
          "text":{"type":"string","minLength":1,"maxLength":220}}}}}}
    body={"model":model,"stream":False,"format":schema,"keep_alive":0,
          "options":{"temperature":.3,"num_predict":1500},
          "messages":[{"role":"system","content":"Scénariste : écris un dialogue en français, sauf langue demandée. "
          "Utilise chaque personnage numéroté au moins une fois. Uniquement les répliques, pas de didascalie."},
          {"role":"user","content":json.dumps({"brief":brief,"personnages":n},ensure_ascii=False)}]}
    for _ in range(2):
        try:
            x=json.loads(planner.request("/api/chat",body)["message"]["content"])
            return validate(x["lines"],n)
        except (KeyError,TypeError,ValueError):
            pass
    raise ValueError("Dialogue non conforme après deux tentatives.")

def validate(lines,n):
    if not isinstance(lines,list) or not 2<=len(lines)<=12:
        raise ValueError("Dialogue de 2 à 12 répliques requis.")
    used=set()
    for x in lines:
        if (not isinstance(x,dict) or set(x)!={"speaker","text"} or type(x["speaker"]) is not int
                or not 0<=x["speaker"]<n or not isinstance(x["text"],str)
                or not 1<=len(x["text"].strip())<=220):
            raise ValueError("Réplique invalide.")
        used.add(x["speaker"])
    if len(used)!=n:
        raise ValueError("Tous les personnages doivent parler.")
    return lines

def render(voices,portraits,lines,consent):
    if not consent:
        raise ValueError("Confirmez les droits sur les références vocales et les portraits.")
    if not 2<=len(voices)<=4 or len(set(voices))!=len(voices) or len(portraits)!=len(voices):
        raise ValueError("Deux à quatre voix différentes et autant de portraits, dans le même ordre.")
    available={key for _,key in cast.choices()}
    if any(key not in available for key in voices):
        raise ValueError("Voix locale indisponible.")
    lines=validate(lines,len(voices))
    paths=[str(Path(p).resolve(strict=True)) for p in portraits]
    if any(Path(p).suffix.lower() not in {".png",".jpg",".jpeg",".webp"} for p in paths):
        raise ValueError("Portraits PNG, JPEG ou WebP requis.")
    timeline=json.loads(regie.sync(list(dict.fromkeys(paths)),4))
    timeline["shots"]=[]
    cursor=0
    srt=[]
    with tempfile.TemporaryDirectory(prefix="eboule-dialogue-") as temp:
        folder=Path(temp)
        entries=[]
        for i,line in enumerate(lines):
            raw=cast.speak(voices[line["speaker"]],line["text"],True)
            audio_length=m.duration(raw)
            if audio_length>30:
                raise ValueError("Réplique trop longue.")
            frames=math.ceil((audio_length+.2)*25)
            length=frames/25
            name=f"line-{i}.wav"
            m.run(["ffmpeg","-nostdin","-v","error","-i",raw,
                   "-af","apad","-t",str(length),"-ar","48000","-ac","1","-c:a","pcm_s16le",name],folder)
            entries.append("file "+name)
            item=next(x for x in timeline["media"] if x["id"]==regie.ident(paths[line["speaker"]]))
            shot=regie.fresh(item)
            shot.update(length=frames,effect="cut",move="still")
            timeline["shots"].append(shot)
            a=t.stamp(cursor*40);b=t.stamp(cursor*40+round(audio_length*1000))
            srt.append(f"{i+1}\n{a} --> {b}\n"+line["text"].strip())
            cursor+=frames
        if cursor>120*25:
            raise ValueError("Pilote limité à deux minutes.")
        (folder/"list.txt").write_text("\n".join(entries)+"\n",encoding="ascii")
        mix=c.destination("dialogues","wav")
        m.run(["ffmpeg","-nostdin","-v","error","-f","concat","-safe","1","-i","list.txt","-c","copy",str(mix)],folder)
        captions=c.destination("dialogues","srt")
        captions.write_text("\n\n".join(srt)+"\n",encoding="utf8")
        out,_=m.export(paths,str(mix),None,str(captions),frise=json.dumps(timeline),clip_gain=0)
    return {"video":out,"audio":str(mix),"srt":str(captions),"repliques":lines,
            "note":"Montage illustré alternant les locuteurs ; pas de synchronisation labiale ni animation neuronale."}

def execute(brief,model,voices,portraits,consent):
    if not consent:
        raise ValueError("Autorisation requise.")
    if not voices or not 2<=len(voices)<=4 or len(portraits or [])!=len(voices):
        raise ValueError("Associez 2 à 4 voix et portraits.")
    return render(voices,portraits,script(brief,model,len(voices)),consent)
