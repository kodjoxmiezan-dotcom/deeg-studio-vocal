"""Assistant local : inventaire en lecture seule, plans d'installation, preuves limitées.
Aucune installation, requête externe ou inférence au simple diagnostic.
"""
import importlib.util
import json
import os
import platform
import shutil
import sys
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request,build_opener,ProxyHandler
from serveur_hybride import NoRedirect
import creation as c
import hybride as h
import comfy_studio as comfy
import transcription as tr
import chant_personnel as seed
import choregraphie as dance
import cinema_agents as cinema
import casting_heritage as casting

ENGINES={
 "ollama":("Ollama","https://ollama.com/download","Installer le moteur, télécharger un modèle local adapté ; démarrer sur 127.0.0.1:11434."),
 "comfy":("ComfyUI","https://github.com/Comfy-Org/ComfyUI","Installer dans un environnement séparé, démarrer sur 127.0.0.1:8188 ; approuver les graphes et poids."),
 "ace":("ACE Music","https://github.com/ACE-Music/ACE-Music-V1-Flash","Installer la version compatible avec le connecteur /api/identity et /api/sessions, puis démarrer sur 127.0.0.1:23765."),
 "chatterbox":("Chatterbox","https://github.com/resemble-ai/chatterbox","Utiliser requirements-clonage.txt et préparer les poids Multilingual V3 ; importer les références autorisées."),
 "sd":("SD-Turbo","https://huggingface.co/stabilityai/sd-turbo","Installer requirements-images.txt et placer les poids compatibles dans .modeles/sd-turbo ; vérifier la licence d'usage."),
 "seed":("Seed-VC et Demucs","https://github.com/Plachtaa/seed-vc","Installer Seed-VC dans son propre environnement ; configurer les quatre chemins EBOULE_SEEDVC_* et les poids Demucs locaux."),
 "whisper":("Faster-Whisper","https://github.com/SYSTRAN/faster-whisper","Installer le moteur et les fichiers complets d'un modèle local de transcription."),
 "wan":("Wan-Dancer","https://github.com/Wan-Video/Wan-Dancer","Installer le moteur et le workflow ComfyUI compatible ; commencer par un essai de 5 secondes."),
 "infinite":("InfiniteTalk","https://github.com/MeiGen-AI/InfiniteTalk","Installer les poids et un profil vidéo audio+image compatible."),
 "mondo":("Mondo Music Video","https://github.com/hodgemann/mondo-music-video","Installation séparée ; sélectionner exclusivement les backends locaux. Le connecteur de production reste à développer.")
}

def root():return c.OUT.parent/"diagnostics-moteurs"
def present(name):
    try:return importlib.util.find_spec(name) is not None
    except (ImportError,ValueError):return False

def get_json(port,route):
    if (port,route) not in ((11434,"/api/tags"),(8188,"/system_stats"),(23765,"/api/identity"),(23765,"/api/info")):
        raise ValueError("Sonde non autorisée.")
    req=Request(f"http://127.0.0.1:{port}"+route)
    with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=3) as res:
        raw=res.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise ValueError("Réponse excessive.")
    return json.loads(raw)

def probe(name):
    details={}
    if name=="ollama":
        models=get_json(11434,"/api/tags").get("models",[])
        found=[x["name"] for x in models if x.get("size",0)>0 and x.get("digest") and "cloud" not in x.get("name","").lower() and not x.get("remote_host") and not x.get("remote_model")]
        details={"modeles_locaux":found};ready=bool(found)
    elif name=="comfy":
        x=get_json(8188,"/system_stats")
        if not isinstance(x.get("system"),dict):raise ValueError("Service non reconnu.")
        details={"profils":comfy.profiles(),"appareils":len(x.get("devices",[]))};ready=True
    elif name=="ace":
        ident=get_json(23765,"/api/identity")
        if ident.get("service")!="acemusic":raise ValueError("Service non reconnu.")
        x=get_json(23765,"/api/info");details={"readiness":x.get("readiness"),"busy":x.get("busy")};ready=x.get("readiness")=="ready"
    elif name=="chatterbox":
        details={"bibliotheques":{x:present(x) for x in ("torch","torchaudio","chatterbox")},"references_importees":len(casting.choices())};ready=all(details["bibliotheques"].values()) and details["references_importees"]>0
    elif name=="sd":
        details={"bibliotheques":{x:present(x) for x in ("torch","diffusers","transformers","safetensors")},"manifeste_modele":(c.MODEL/"model_index.json").is_file()};ready=all(details["bibliotheques"].values()) and details["manifeste_modele"]
    elif name=="seed":
        ready=seed.preflight();details={"prerequis_verifies":bool(ready)}
    elif name=="whisper":
        details={"bibliotheque":present("faster_whisper"),"modeles":tr.installed()};ready=bool(details["bibliotheque"] and details["modeles"])
    elif name=="wan":
        details={"profils_danse":dance.profiles(),"input_configure":Path(os.getenv("EBOULE_COMFY_INPUT_DIR") or "__absent__").is_dir()};ready=bool(details["profils_danse"] and details["input_configure"])
    elif name=="infinite":
        details={"profils_audio_image":[x for x in cinema.profiles() if x not in dance.profiles()]};ready=bool(details["profils_audio_image"])
    else:
        details={"cli_detectee":bool(shutil.which("mondo-music-video-agent")),"connecteur":False};ready=False
    return ready,details

def inspect(name,network):
    title,url,instructions=ENGINES[name]
    item={"id":name,"moteur":title,"source":url,"installation":instructions,
          "etat":"non_confirme","inference_testee":False}
    if name in ("ollama","comfy","ace") and not network:
        item["detail"]="Sonde locale non autorisée.";return item
    try:
        ready,details=probe(name)
        item.update(etat="prerequis_detectes" if ready else "incomplet",details=details)
    except Exception as exc:item["detail"]="Diagnostic incomplet : "+type(exc).__name__
    return item

def report(network=False):
    # No public networking. Explicit consent even for loopback service probes.
    hw=h.report()
    c.OUT.parent.mkdir(parents=True,exist_ok=True)
    free=round(shutil.disk_usage(c.OUT.parent).free/2**30,1)
    with ThreadPoolExecutor(max_workers=3) as pool:
        engines=list(pool.map(lambda x:inspect(x,network is True),ENGINES))
    warnings=[]
    if not hw["gpu_pytorch"]:warnings.append("GPU PyTorch non détecté dans cet environnement ; pilote, bibliothèque ou matériel à vérifier.")
    if free<30:warnings.append("Moins de 30 Gio libres : éviter les téléchargements lourds avant vérification.")
    if not hw["ffmpeg"] or not hw["ffprobe"]:warnings.append("FFmpeg et FFprobe nécessaires au montage.")
    if any(x.get("backend")=="MPS" for x in hw["gpu_pytorch"]):warnings.append("Apple Silicon : mémoire unifiée, vérifier la prise en charge de chaque moteur.")
    r={"date_unix":time.time(),"python":platform.python_version(),"materiel":hw,"disque_libre_gio":free,
       "moteurs":engines,"alertes":warnings,"note":"Détection de prérequis uniquement. Ni installation, ni preuve de génération, ni garantie de licence commerciale."}
    target=root()/"dernier-diagnostic.json";comfy.write_json(target,r)
    return r,str(target)
