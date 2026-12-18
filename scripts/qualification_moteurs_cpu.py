"""Real free-runner qualification; synthetic inputs, strictly local inference.
Each case produces independent, verifiable evidence. No cloud inference API.
A ComfyUI core-node run proves only the real transport/execution protocol.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import subprocess
import time
import wave
import numpy as np
from PIL import Image
import creation as c
import comfy_studio as comfy
import projets_montage as pm

def evidence(kind,path,detail,started,scope="inference_neuronale"):
    p=Path(path).resolve(strict=True)
    r={"moteur":kind,"etat":"sortie_produite","portee":scope,
       "sha256":pm.digest(p),"octets":p.stat().st_size,"secondes":round(time.monotonic()-started,2),
       "details":detail,"note":"Entrée synthétique, contrôle technique seulement."}
    dest=c.destination("preuves-"+kind,"json")
    comfy.write_json(dest,r)
    print(json.dumps(r,ensure_ascii=False,indent=2),flush=True)
    return r,str(dest)

def ollama(model):
    import planificateur_ia as plan
    start=time.monotonic()
    found=[x for x in plan.request("/api/tags").get("models",[]) if x.get("name")==model]
    if len(found)!=1 or model not in plan.models():raise ValueError("Modèle local non confirmé.")
    result=plan.plan("Clip instrumental de cinq secondes : une cour éclairée par le soleil et un jardin fleuri.",model,2,5,False)
    out=c.destination("qualification-ollama","json")
    comfy.write_json(out,result)
    return evidence("ollama",out,{"modele":model,"digest":found[0]["digest"],"scenes":len(result["scenes"])},start)

def signal(path):
    from qualification_voix import acoustic
    return acoustic(path)

def demucs():
    import retouches_locales as ret
    start=time.monotonic()
    source=c.destination("qualification-demucs-source","wav")
    sr=44100;t=np.arange(sr*6)/sr
    # Original signal: three tones with a rhythmic envelope. No human recording.
    x=.16*np.sin(2*np.pi*220*t)*(.6+.4*np.sin(2*np.pi*2*t))+.12*np.sin(2*np.pi*440*t)+.05*np.sin(2*np.pi*880*t)
    a=(np.column_stack([x,x])*32767).astype("<i2")
    with wave.open(str(source),"wb") as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes(a.tobytes())
    files=ret.separate(source)
    if len(files)!=2 or files[0]==files[1]:raise ValueError("Deux pistes attendues.")
    items=[{"nom":Path(f).parent.name,"sha256":pm.digest(f),**signal(f)} for f in files]
    if any(abs(x["duration"]-6)>.15 for x in items) or items[0]["sha256"]==items[1]["sha256"]:
        raise ValueError("Pistes non conformes.")
    if max(x["rms_dbfs"] for x in items)<-45:raise ValueError("Sorties silencieuses.")
    r,report=evidence("demucs",files[0],{"modele":"htdemucs","pistes":items,"limite":"Pas une mesure de séparation sur chant humain."},start)
    return r,report,files

def sd():
    start=time.monotonic()
    out=c.illustrer("Photorealistic flowering garden in a contemporary Ivorian town, bright daylight, no text",42,"CPU local",False)
    with Image.open(out) as img:
        img.load();dims=img.size
        if min(dims)<256 or np.asarray(img.convert("RGB")).std()<5:raise ValueError("Image uniforme ou trop petite.")
    return evidence("sd",out,{"modele":"stabilityai/sd-turbo","revision":"b261bac6fd2cf515557d5d0707481eafa0485ec2","dimensions":dims,"seed":42},start)

def chatterbox():
    import casting_heritage as cast
    import qualification_neurale as neural
    start=time.monotonic()
    synthetic,_=neural.piper_speak(neural.PHRASE,True)
    out=cast.synthesize_reference(Path(synthetic),"Bonjour, bienvenue dans notre studio.",100)
    info=signal(out)
    if info["duration"]<1 or info["rms_dbfs"]<-45:raise ValueError("Audio non conforme.")
    return evidence("chatterbox",out,{"modele":"Multilingual V3","reference":"voix Piper de synthèse, pas de voix personnelle",**info},start)

def comfy_core():
    start=time.monotonic()
    # Not a neural graph: only verified core nodes, no arbitrary custom node.
    name="qualification-core"
    profile={"kind":"image","bindings":{},"graph":{
        "1":{"class_type":"EmptyImage","inputs":{"width":320,"height":240,"batch_size":1,"color":2208224}},
        "2":{"class_type":"SaveImage","inputs":{"filename_prefix":"eboule_qualification_core","images":["1",0]}}}}
    dest=comfy.root()/"profils"/(name+".json")
    if dest.exists():raise ValueError("Profil d'essai existant : ne pas écraser.")
    comfy.write_json(dest,profile)
    if not comfy.validate_profile(name,"Local",True)["compatible_noeuds"]:raise ValueError("Classes centrales indisponibles.")
    key=comfy.submit(name,"Local","","",42,1,True)
    for _ in range(60):
        msg,files=comfy.collect(key,True)
        if files:
            if len(files)!=1:raise ValueError("Une seule image attendue.")
            with Image.open(files[0]) as im:
                if im.size!=(320,240):raise ValueError("Dimensions incorrectes.")
            return evidence("comfy",files[0],{"job":key,"dimensions":[320,240],"note":"Core EmptyImage → SaveImage ; aucun poids IA."},start,"protocole_reel_non_neuronal")
        if any(w in msg for w in ("échoué","incertaine","aucune sortie")):raise ValueError(msg)
        time.sleep(2)
    raise TimeoutError("Tâche ComfyUI non terminée ; pas de réémission.")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("moteur",choices=["ollama","demucs","sd","chatterbox","comfy"])
    parser.add_argument("--model",default="qwen2.5:1.5b-instruct")
    args=parser.parse_args()
    if args.moteur=="ollama":ollama(args.model)
    else:{"demucs":demucs,"sd":sd,"chatterbox":chatterbox,"comfy":comfy_core}[args.moteur]()

if __name__=="__main__":
    try:main()
    except subprocess.CalledProcessError as exc:
        # CI uses synthetic inputs only; expose the failing worker's stderr
        # here, not in the user-facing production adapter.
        print((exc.stderr or b"").decode("utf-8","replace")[-6000:],file=sys.stderr)
        raise

