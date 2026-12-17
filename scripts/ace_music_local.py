"""Client ACE Music local, sans URL ni commande issue du scénariste."""
import json
import re
import wave
from urllib.request import Request, build_opener, ProxyHandler
from serveur_hybride import NoRedirect
import creation as c

BASE="http://127.0.0.1:23765"
NAME="ACE Music local"
ID=re.compile(r"[0-9a-f]{32}")
MAX_AUDIO=256*1024*1024


def checked(key):
    if not isinstance(key,str) or not ID.fullmatch(key):
        raise ValueError("Identifiant ACE invalide.")
    return key


def connect(route,payload=None):
    if route not in ("/api/identity","/api/info","/api/sessions") and not re.fullmatch(r"/api/sessions/[0-9a-f]{32}(/wav)?",route):
        raise ValueError("Route ACE non autorisée.")
    req=Request(BASE+route,data=json.dumps(payload,allow_nan=False).encode() if payload is not None else None,
                headers={"Content-Type":"application/json"})
    return build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=45)


def request(route,payload=None):
    with connect(route,payload) as res:
        data=res.read(2*1024*1024+1)
    if len(data)>2*1024*1024:
        raise ValueError("Réponse ACE excessive.")
    return json.loads(data)


def health():
    identity=request("/api/identity")
    if identity.get("service")!="acemusic":
        raise ValueError("Le service local n'est pas ACE Music.")
    info=request("/api/info")
    return {"version":identity.get("version"),"readiness":info.get("readiness"),
            "audio_device":info.get("audio_device"),"lm_backend":info.get("lm_backend"),
            "busy":info.get("busy")}


def submit(style,lyrics,duration,seed):
    if not isinstance(style,str) or not 1<=len(style.strip())<=500 or not isinstance(lyrics,str) or len(lyrics)>10000:
        raise ValueError("Description musicale ou paroles invalides.")
    if not 5<=int(duration)<=120 or not 0<=int(seed)<=2**32-1:
        raise ValueError("Paramètres musicaux hors limites.")
    info=health()
    if info["readiness"]!="ready":
        raise ValueError("ACE Music n'est pas prêt ; vérifiez les modèles locaux.")
    result=request("/api/sessions",{"caption":style,"lyrics":lyrics,"duration":int(duration),
                                   "max_duration":int(duration),"seed":int(seed),"batch":1})
    return checked(result["id"])


def collect(key):
    key=checked(key)
    state=request("/api/sessions/"+key)["status"]
    if state in ("failed","stopped","paused"):
        raise ValueError("Session ACE "+state+" ; aucune relance automatique.")
    if state in ("created","queued","running","pausing"):
        return None
    if state!="complete":
        raise ValueError("État ACE inconnu.")
    target=c.destination("ace-music","wav")
    tmp=target.with_suffix(".part")
    try:
        with connect("/api/sessions/"+key+"/wav") as res,tmp.open("xb") as f:
            size=0
            for chunk in iter(lambda:res.read(1024*1024),b""):
                size+=len(chunk)
                if size>MAX_AUDIO:
                    raise ValueError("Audio ACE trop volumineux.")
                f.write(chunk)
        with wave.open(str(tmp),"rb") as w:
            if w.getnframes()<=0 or w.getframerate()<=0 or w.getnchannels() not in (1,2):
                raise ValueError("Audio ACE invalide.")
        tmp.replace(target)
        return str(target)
    finally:
        tmp.unlink(missing_ok=True)
