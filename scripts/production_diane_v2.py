"""Production par lots Diane : modèle chargé une seule fois, reprise contrôlée.
Entrée facultative : JSON [{"id":"Q001","texte":"Question à lire"}].
Les sorties restent dans sorties-video-local, hors Git.
"""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path
from preparer_reference_video import preparer
from cloner_voix import passages
from lot_pilote_diane import QUESTIONS

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def charger(path):
    rows = json.loads(path.read_text(encoding="utf-8")) if path else [{"id":f"DIANE_Q{i:03d}","texte":q} for i,q in enumerate(QUESTIONS,1)]
    if not isinstance(rows,list) or not rows:
        raise ValueError("Corpus vide ou invalide")
    seen=set()
    for q in rows:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}",q["id"]) or q["id"].lower() in seen:
            raise ValueError("Identifiant invalide ou dupliqué")
        if not isinstance(q["texte"],str) or not 1 <= len(q["texte"].strip()) <= 500:
            raise ValueError("Texte invalide")
        seen.add(q["id"].lower())
    return rows

def save(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(path)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--corpus",type=Path)
    p.add_argument("--autorisation",action="store_true")
    p.add_argument("--diagnostic",action="store_true")
    a=p.parse_args()
    rows=charger(a.corpus)
    if not a.diagnostic and not a.autorisation:
        p.error("Autorisation requise")
    root=Path(__file__).resolve().parents[1]/"sorties-video-local"/"DIANE_FR_085_V2"
    with tempfile.TemporaryDirectory() as temp:
        ref=Path(temp)/"ref.wav"
        stats=preparer(a.source,ref,0,10)
        print(json.dumps(stats),flush=True)
        if a.diagnostic:
            return
        import torch
        import torchaudio
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        device="cuda" if torch.cuda.is_available() else "cpu"
        root.mkdir(parents=True,exist_ok=True)
        state=root/"manifest.json"
        key=sha(ref)
        data=json.loads(state.read_text(encoding="utf-8")) if state.exists() else {"profil":"DIANE_FR_085","reference_sha256":key,"vitesse":85,"questions":{}}
        if data["reference_sha256"]!=key:
            raise ValueError("Référence modifiée : archiver le dossier de sortie avant reprise.")
        model=None
        for q in rows:
            ident=q["id"]
            target=root/(ident+".mp3")
            old=data["questions"].get(ident,{})
            if old.get("texte")==q["texte"] and target.is_file() and old.get("sha256")==sha(target):
                print(ident,"repris",flush=True)
                continue
            if model is None:
                model=ChatterboxMultilingualTTS.from_pretrained(device=device,t3_model="v3")
                model.prepare_conditionals(str(ref),exaggeration=0.32)
            parts=[]
            with torch.inference_mode():
                for part in passages(q["texte"]):
                    if parts:
                        parts.append(torch.zeros(round(model.sr*.32)))
                    parts.append(model.generate(part,language_id="fr",exaggeration=.32,cfg_weight=.35,temperature=.7).flatten().cpu())
            raw=Path(temp)/"raw.wav"
            torchaudio.save(str(raw),torch.cat(parts).unsqueeze(0),model.sr)
            out=root/(ident+".tmp.mp3")
            subprocess.run(["ffmpeg","-v","error","-y","-i",str(raw),"-af","atempo=0.85,loudnorm=I=-16:TP=-1.5:LRA=11","-ar","44100","-ac","1","-b:a","96k",str(out)],check=True)
            duration=float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(out)],text=True))
            if duration<=0 or out.stat().st_size==0:
                raise ValueError("Sortie invalide")
            out.replace(target)
            data["questions"][ident]={"texte":q["texte"],"audio":target.name,"sha256":sha(target),"duree_secondes":duration,"validation":"a_ecouter"}
            save(state,data)
            print(ident,"généré",flush=True)
if __name__=="__main__":
    main()
