"""Moteur Pocket TTS : processus isolé, référence et résultats locaux."""
import argparse
import json
import os
from pathlib import Path
import time
import wave

LANGUAGES = ("french", "french_24l")

def model_for(language):
    if language not in LANGUAGES:
        raise ValueError("Seuls les modèles français sont proposés.")
    from pocket_tts import TTSModel
    model = TTSModel.load_model(language=language)
    if not getattr(model, "has_voice_cloning", False):
        raise PermissionError("Poids AVEC reproduction vocale indisponibles. Autorisez l'accès au modèle Kyutai sur Hugging Face.")
    return model

def metrics(samples, sr):
    import numpy as np
    a=np.asarray(samples,dtype=np.float32).reshape(-1)
    if not a.size or not np.isfinite(a).all() or np.max(np.abs(a)) < 1e-4:
        raise ValueError("Audio vide, muet ou invalide.")
    frames=[a[i:i+round(sr*.02)] for i in range(0,len(a),round(sr*.02))]
    quiet=sum(len(x) for x in frames if np.sqrt(np.mean(x*x))<.01)
    return {"duree_s":round(len(a)/sr,3),"silence_fraction_seuil_moins40db":round(quiet/len(a),3),
            "pic_dbfs":round(float(20*np.log10(np.max(np.abs(a)))),2)}

def write_wav(path,samples,sr):
    import numpy as np
    a=np.asarray(samples,dtype=np.float32).reshape(-1)
    if path.exists(): raise FileExistsError(path)
    tmp=path.with_suffix(".tmp")
    with wave.open(str(tmp),"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(np.round(np.clip(a,-1,1)*32767).astype("<i2").tobytes())
    tmp.rename(path)

def load_jobs(path,pilot):
    all_rows=json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(all_rows,list): raise ValueError("Plan JSON non reconnu.")
    rows=[r for r in all_rows if r.get("audio_attendu") and r.get("personnage")=="Professeur"]
    import re
    if not rows or len(rows)>1000 or len({r["id"] for r in rows})!=len(rows):
        raise ValueError("Répliques professeur absentes ou dupliquées.")
    for r in rows:
        if not re.fullmatch(r"VOIX_\d{3}",r["id"]) or r["audio_attendu"]!=r["id"]+".wav" or not isinstance(r["texte"],str) or not 0<len(r["texte"].strip())<=5000:
            raise ValueError("Réplique ou identifiant invalide.")
    if pilot:
        ids={"VOIX_001","VOIX_005","VOIX_083"}
        chosen=[r for r in rows if r["id"] in ids]
        return chosen if len(chosen)==3 else rows[:3]
    return rows

def produce(model, ref, rows, out, language):
    state=model.get_state_for_audio_prompt(ref)
    results=[]
    for r in rows:
        start=time.perf_counter()
        audio=model.generate_audio(state,r["texte"],copy_state=True).detach().cpu().numpy()
        stats=metrics(audio, model.sample_rate)
        write_wav(out/r["audio_attendu"],audio,model.sample_rate)
        elapsed=time.perf_counter()-start
        stats.update(id=r["id"],personnage="Professeur",texte=r["texte"],calcul_s=round(elapsed,3),
                     ratio_audio_sur_calcul=round(stats["duree_s"]/max(elapsed,.001),3))
        results.append(stats)
        print(r["id"],stats["duree_s"],"s audio /",stats["calcul_s"],"s calcul",flush=True)
        (out/"rapport.json").write_text(json.dumps({"moteur":"Pocket TTS 4.0.1","langue":language,"pistes":results,
            "validation":"Écoute humaine requise ; aucune mesure de ressemblance automatique."},ensure_ascii=False,indent=2),encoding="utf-8")
    return results

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=["prepare","pilot","full"])
    p.add_argument("--language",choices=LANGUAGES,required=True)
    p.add_argument("--ref",type=Path)
    p.add_argument("--plan",type=Path)
    p.add_argument("--out",type=Path)
    args=p.parse_args()
    if args.mode=="prepare":
        model_for(args.language)
        print("POIDS FRANÇAIS AVEC REPRODUCTION VOCALE CHARGÉS.")
        return
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    os.environ.pop("HF_TOKEN",None)
    if not args.ref or not args.ref.is_file() or args.ref.suffix.lower()!=".wav":
        raise ValueError("Référence locale personnelle WAV requise.")
    if not args.plan or not args.out: raise ValueError("Plan et sortie requis.")
    rows=load_jobs(args.plan,args.mode=="pilot")
    args.out.mkdir(parents=True,exist_ok=False)
    import torch
    torch.set_num_threads(2)
    start=time.perf_counter()
    model=model_for(args.language)
    print("Chargement du modèle :",round(time.perf_counter()-start,3),"s",flush=True)
    with torch.inference_mode():
        produce(model,args.ref,rows,args.out,args.language)

if __name__=="__main__": main()
