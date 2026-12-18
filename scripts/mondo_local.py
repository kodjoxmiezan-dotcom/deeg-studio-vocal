"""Narrow adapter to Mondo's documented local status API.
No quote, upload, start, settings change, paid backend, or automatic fallback.
"""
import json
from urllib.request import Request, build_opener, ProxyHandler
from serveur_hybride import NoRedirect

def status(consent=False):
    if consent is not True:
        raise ValueError("Autorisez la lecture du statut local Mondo.")
    req=Request("http://127.0.0.1:8091/api/status",method="GET",
                headers={"Accept":"application/json"})
    with build_opener(ProxyHandler({}),NoRedirect()).open(req,timeout=5) as res:
        data=res.read(2*1024*1024+1)
    if len(data)>2*1024*1024:raise ValueError("Réponse Mondo excessive.")
    x=json.loads(data)
    # Never return paths, project names, credentials, raw settings or media.
    if not isinstance(x,dict) or not isinstance(x.get("runtime"),dict):
        raise ValueError("API Mondo non reconnue.")
    return {"service":"Mondo Music Video","protocole":"GET /api/status",
            "runtime_detecte":True,"prompts_prets":x.get("prompts_ready") is True,
            "inference_testee":False,"production_automatique":False,
            "note":"Connecteur de statut uniquement. Sélection et validation des backends locaux dans Mondo."}
