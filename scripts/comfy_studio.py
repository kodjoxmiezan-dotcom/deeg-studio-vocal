"""Orchestration ComfyUI privée, profils approuvés et tâches persistantes."""
from pathlib import Path, PurePosixPath
import hashlib
import io
from urllib.parse import quote
import json
import os
import re
import tempfile
from uuid import uuid4
from urllib.parse import urlsplit, urlencode
from urllib.request import Request, build_opener, ProxyHandler
from serveur_hybride import NoRedirect
import creation as c

ID = re.compile(r"[A-Za-z0-9_-]{1,80}")
EXT = {"image":{".png",".jpg",".jpeg",".webp"},
       "audio":{".wav",".mp3"}, "video":{".mp4"}}
MAX_JSON = 4*1024*1024
MAX_FILE = 256*1024*1024


def root():
    return c.OUT.parent / "comfy-studio"


def checked(name):
    if not isinstance(name,str) or not ID.fullmatch(name):
        raise ValueError("Identifiant invalide.")
    return name


def endpoint(mode):
    if mode == "Local":
        return "http://127.0.0.1:8188", ""
    if mode != "Serveur privé":
        raise ValueError("Moteur inconnu.")
    base = os.getenv("EBOULE_COMFY_URL","").rstrip("/")
    token = os.getenv("EBOULE_COMFY_TOKEN","")
    p = urlsplit(base)
    if (p.scheme != "https" or not p.hostname or p.username or p.password or
            p.query or p.fragment or not token or any(ord(x)<33 or ord(x)>126 for x in token)):
        raise ValueError("Serveur ComfyUI HTTPS et jeton privé requis.")
    return base,token


def connect(mode, route, payload=None):
    base,token = endpoint(mode)
    headers = {"Content-Type":"application/json"}
    if token:
        headers["Authorization"] = "Bearer "+token
    req = Request(base+route,data=json.dumps(payload,allow_nan=False).encode() if payload is not None else None,
                  headers=headers)
    return build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=30)


def request(mode, route, payload=None):
    with connect(mode,route,payload) as r:
        data = r.read(MAX_JSON+1)
        if len(data)>MAX_JSON:
            raise ValueError("Réponse JSON trop grande.")
    return json.loads(data)


def approve(consent):
    if not consent:
        raise ValueError("Autorisez explicitement l'exécution du workflow et ses éventuels coûts.")


def profiles():
    folder = root()/"profils"
    return sorted(p.stem for p in folder.glob("*.json") if ID.fullmatch(p.stem) and not p.is_symlink())


def install_ace():
    source=Path(__file__).resolve().parent/"profils_comfy"/"ace-step-15-fr.json"
    dest=root()/"profils"/source.name
    dest.parent.mkdir(parents=True,exist_ok=True)
    try:
        with dest.open("x",encoding="utf8") as f:
            f.write(source.read_text(encoding="utf8"))
    except FileExistsError:
        pass
    return dest.stem


def profile(name):
    p = root()/"profils"/(checked(name)+".json")
    if p.is_symlink() or p.stat().st_size>MAX_JSON:
        raise ValueError("Profil non autorisé.")
    x = json.loads(p.read_text(encoding="utf8"))
    if x.get("kind") not in EXT or not isinstance(x.get("graph"),dict) or not x["graph"]:
        raise ValueError("Profil de workflow invalide.")
    for node in x["graph"].values():
        if not isinstance(node,dict) or not isinstance(node.get("class_type"),str) or not isinstance(node.get("inputs"),dict):
            raise ValueError("Export JSON API ComfyUI requis, pas le JSON visuel.")
    if not isinstance(x.get("bindings"),dict) or not set(x["bindings"]) <= {"prompt","lyrics","seed","duration","reference","audio_reference"}:
        raise ValueError("Paramètres du profil invalides.")
    for field, refs in x["bindings"].items():
        if isinstance(refs,list) and len(refs)==2 and isinstance(refs[0],str):
            refs=[refs]
        if not isinstance(refs,list) or not refs:
            raise ValueError("Paramètre non trouvé dans le graphe.")
        for ref in refs:
            if not isinstance(ref,list) or len(ref)!=2 or not all(isinstance(v,str) for v in ref) or ref[0] not in x["graph"] or ref[1] not in x["graph"][ref[0]]["inputs"]:
                raise ValueError("Paramètre non trouvé dans le graphe.")
        x["bindings"][field]=refs
    return x


def write_json(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf8",dir=path.parent,delete=False) as f:
        temp=Path(f.name)
        try:
            json.dump(data,f,ensure_ascii=False,allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)


def job_path(key):
    return root()/"taches"/(checked(key)+".json")


def jobs():
    return sorted((p.stem for p in (root()/"taches").glob("*.json")
                   if ID.fullmatch(p.stem) and not p.is_symlink()),reverse=True)


def health(mode, consent):
    approve(consent)
    x=request(mode,"/system_stats")
    return {"system":x.get("system",{}),"devices":x.get("devices",[])}


def validate_profile(name, mode, consent):
    approve(consent)
    x=profile(name)
    missing=[]
    for cls in sorted({node["class_type"] for node in x["graph"].values()}):
        info=request(mode,"/object_info/"+quote(cls,safe=""))
        if cls not in info:
            missing.append(cls)
    return {"profil":name,"type":x["kind"],"noeuds_manquants":missing,
            "compatible_noeuds":not missing,
            "note":"Vérification des classes uniquement ; les poids et les paramètres restent à qualifier."}


def upload_reference(mode, path, consent):
    approve(consent)
    from PIL import Image, ImageOps
    path=Path(path)
    if not path.is_file() or path.stat().st_size>25*1024*1024:
        raise ValueError("Image de référence absente ou supérieure à 25 Mio.")
    with Image.open(path) as im:
        if im.format not in ("PNG","JPEG","WEBP") or max(im.size)>4096:
            raise ValueError("Image de référence PNG, JPEG ou WebP, maximum 4096 pixels.")
        out=io.BytesIO()
        ImageOps.exif_transpose(im).convert("RGB").save(out,format="PNG")
    data=out.getvalue()
    if len(data)>25*1024*1024:
        raise ValueError("Image normalisée trop grande.")
    filename=uuid4().hex+".png"
    boundary="eboule-"+uuid4().hex
    body=(f"--{boundary}\r\nContent-Disposition: form-data; name=\"image\"; filename=\"{filename}\"\r\n"
          "Content-Type: image/png\r\n\r\n").encode()+data+(
          f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"type\"\r\n\r\ninput"
          f"\r\n--{boundary}--\r\n").encode()
    base,token=endpoint(mode)
    headers={"Content-Type":"multipart/form-data; boundary="+boundary}
    if token:
        headers["Authorization"]="Bearer "+token
    req=Request(base+"/upload/image",data=body,headers=headers)
    with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=60) as r:
        raw=r.read(MAX_JSON+1)
    if len(raw)>MAX_JSON:
        raise ValueError("Réponse trop grande.")
    x=json.loads(raw)
    if x.get("name")!=filename or x.get("subfolder","")!="" or x.get("type")!="input":
        raise ValueError("Référence distante non reconnue.")
    return filename


def stage_audio(mode, path, consent):
    """Stage a generated dialogue track in an administrator-configured local input folder."""
    approve(consent)
    if mode!="Local":
        raise ValueError("Les références audio de ce pilote restent sur le moteur local.")
    folder=os.environ.get("EBOULE_COMFY_INPUT_DIR","")
    if not folder or not Path(folder).is_dir():
        raise ValueError("Configurez EBOULE_COMFY_INPUT_DIR vers le dossier input local de ComfyUI.")
    import wave
    import shutil
    source=Path(path)
    if not source.is_file() or source.suffix.lower()!=".wav" or source.stat().st_size>25*1024*1024:
        raise ValueError("Piste WAV locale de 25 Mio maximum requise.")
    with wave.open(str(source),"rb") as w:
        if not 0<w.getnframes()/w.getframerate()<=35 or w.getnchannels() not in (1,2):
            raise ValueError("Piste audio de 35 secondes maximum requise.")
    name="eboule-dialogue-"+uuid4().hex+".wav"
    dest=Path(folder).resolve()/name
    with dest.open("xb") as out, source.open("rb") as inp:
        shutil.copyfileobj(inp,out)
    return name


def submit(name,mode,prompt,lyrics,seed,duration,consent,reference=None,audio_reference=None):
    approve(consent)
    base,_=endpoint(mode)
    x=profile(name)
    if len(prompt or "")>2000 or len(lyrics or "")>10000 or not 0<=int(seed)<=2**32-1 or not 1<=int(duration)<=300:
        raise ValueError("Paramètres hors limites.")
    values=dict(prompt=prompt or "",lyrics=lyrics or "",seed=int(seed),duration=int(duration))
    if "audio_reference" in x["bindings"]:
        if not audio_reference or mode!="Local":
            raise ValueError("Ce profil exige une piste audio et un moteur local.")
        values["audio_reference"]=stage_audio(mode,audio_reference,consent)
    elif audio_reference:
        raise ValueError("Ce profil ne prend pas de piste audio.")
    if reference and "reference" not in x["bindings"]:
        raise ValueError("Ce profil ne prend pas d’image de référence.")
    if "reference" in x["bindings"]:
        if not reference:
            raise ValueError("Ce profil exige une image de référence.")
        values["reference"]=upload_reference(mode,reference,consent)
    for field,refs in x["bindings"].items():
        for node,key in refs:
            x["graph"][node]["inputs"][key]=values[field]
    key=uuid4().hex
    # Enregistrer avant POST : une coupure ne déclenche jamais un nouvel envoi.
    rec=dict(key=key,mode=mode,endpoint_hash=hashlib.sha256(base.encode()).hexdigest(),
             kind=x["kind"],profile=name,state="soumission_incertaine",files=[])
    write_json(job_path(key),rec)
    try:
        response=request(mode,"/prompt",{"prompt":x["graph"],"client_id":key})
        rec["prompt_id"]=checked(response["prompt_id"])
        rec["state"]="soumis"
        write_json(job_path(key),rec)
    except Exception as exc:
        raise ValueError("Soumission non confirmée. Ne pas relancer sans vérifier la file ComfyUI. Référence locale : "+key) from exc
    return key


def file_ref(item,kind):
    filename=item.get("filename","")
    folder=item.get("subfolder","")
    if (item.get("type","output")!="output" or not filename or
            filename in (".","..") or "/" in filename or "\\" in filename or ":" in filename or
            Path(filename).suffix.lower() not in EXT[kind] or
            not isinstance(folder,str) or "\\" in folder or ":" in folder or
            PurePosixPath(folder).is_absolute() or ".." in PurePosixPath(folder).parts):
        return None
    return dict(filename=filename,subfolder=folder,type="output")


def collect(key,consent):
    approve(consent)
    path=job_path(key)
    rec=json.loads(path.read_text(encoding="utf8"))
    if rec.get("key")!=key:
        raise ValueError("Tâche invalide.")
    base,_=endpoint(rec["mode"])
    if hashlib.sha256(base.encode()).hexdigest()!=rec["endpoint_hash"]:
        raise ValueError("Le serveur configuré a changé depuis la soumission.")
    if rec["state"]=="termine":
        return "Production déjà récupérée.",rec["files"]
    if not rec.get("prompt_id"):
        return "Soumission incertaine. Vérifiez la file sur ComfyUI avant toute relance.",[]
    pid=checked(rec["prompt_id"])
    x=request(rec["mode"],"/history/"+pid).get(pid)
    if not x:
        return "Production en attente ou en cours.",[]
    status=x.get("status",{})
    if status.get("status_str")=="error":
        rec["state"]="erreur";write_json(path,rec)
        return "Le workflow a échoué sur le serveur.",[]
    if not status.get("completed"):
        return "Production en cours.",[]
    refs=[]
    for node in x.get("outputs",{}).values():
        for field in ("images","audio","videos","gifs"):
            for item in node.get(field,[]):
                ref=file_ref(item,rec["kind"])
                if ref and ref not in refs:
                    refs.append(ref)
    if not refs or len(refs)>32:
        return "Production terminée, mais aucune sortie compatible (ou trop de fichiers). Vérifiez les nœuds Save.",[]
    files=list(rec["files"])
    for i,ref in enumerate(refs):
        if i<len(files) and Path(files[i]).is_file():
            continue
        if i<len(files):
            raise ValueError("Une sortie déjà récupérée a été déplacée.")
        target=c.destination("comfy-"+rec["kind"],Path(ref["filename"]).suffix.lower().lstrip("."))
        tmp=target.with_suffix(".part")
        try:
            with connect(rec["mode"],"/view?"+urlencode(ref)) as r, tmp.open("xb") as f:
                n=0
                for chunk in iter(lambda:r.read(1024*1024),b""):
                    n+=len(chunk)
                    if n>MAX_FILE:
                        raise ValueError("Fichier au-delà de 256 Mio.")
                    f.write(chunk)
                if not n:
                    raise ValueError("Fichier vide.")
            if rec["kind"]=="image":
                from PIL import Image
                with Image.open(tmp) as im:
                    im.verify()
            os.replace(tmp,target)
            files.append(str(target))
            rec["files"]=files
            write_json(path,rec)
        finally:
            tmp.unlink(missing_ok=True)
    rec["state"]="termine";write_json(path,rec)
    return "Production récupérée dans Mes créations.",files
