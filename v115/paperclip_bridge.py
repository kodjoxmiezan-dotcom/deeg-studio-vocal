"""Optional Paperclip control-plane integration. Muse.ai remains the only production agent."""
import json, urllib.request, urllib.parse, urllib.error, ipaddress, re
from pathlib import Path
from muse_studio import load, validated, write_json

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class Paperclip:
    def __init__(self, url, company, token):
        u=urllib.parse.urlsplit(url.strip().rstrip("/"))
        if u.scheme not in ("http","https") or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ("","/api"):
            raise ValueError("Adresse Paperclip invalide.")
        if u.scheme=="http":
            try: local=ipaddress.ip_address(u.hostname).is_loopback
            except ValueError: local=u.hostname=="localhost"
            if not local: raise ValueError("HTTPS obligatoire hors de cet ordinateur.")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}",company.strip()):
            raise ValueError("Identifiant d'entreprise Paperclip invalide.")
        if not token.strip() or "\n" in token or "\r" in token:
            raise ValueError("Une clé Paperclip est requise.")
        self.base=urllib.parse.urlunsplit((u.scheme,u.netloc,"/api","",""))
        self.company=company.strip(); self.token=token.strip()
        self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def request(self, method, path, body=None):
        data=None if body is None else json.dumps(body,ensure_ascii=False).encode("utf-8")
        req=urllib.request.Request(self.base+path,data=data,method=method,headers={
            "Authorization":"Bearer "+self.token,"Content-Type":"application/json","Accept":"application/json"})
        try:
            with self.opener.open(req,timeout=5) as resp:
                raw=resp.read(4*1024*1024+1)
                if len(raw)>4*1024*1024: raise ValueError("Réponse Paperclip trop volumineuse.")
                return json.loads(raw) if raw else None
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Paperclip : accès refusé ou requête non acceptée (HTTP {e.code}).") from None
        except (urllib.error.URLError, OSError):
            raise RuntimeError("Paperclip indisponible. La mission Muse.ai reste locale.") from None
    @property
    def issues(self): return "/companies/"+self.company+"/issues"
    def sync(self, p, snapshot):
        """Mirror one issue per local mission; no source, prompt, attachment or credential is sent."""
        p=Path(p); mapping=p/"paperclip.json"
        title="ÉBOULÉ "+p.name
        payload={"title":title,"description":snapshot["description"],"status":snapshot["status"]}
        old={}
        if mapping.exists(): old=json.loads(mapping.read_text(encoding="utf-8"))
        issue_id=old.get("id") if old.get("base")==self.base and old.get("company")==self.company else None
        if issue_id is None:
            items=self.request("GET",self.issues+"?q="+urllib.parse.quote(title))
            if isinstance(items,dict): items=items.get("items")
            if not isinstance(items,list): raise RuntimeError("Liste Paperclip inattendue, création interrompue.")
            matches=[x for x in items if isinstance(x,dict) and x.get("title")==title]
            if len(matches)>1: raise RuntimeError("Plusieurs tâches identiques : vérification nécessaire.")
            if matches: issue_id=matches[0].get("id")
            else:
                created=self.request("POST",self.issues,{**payload,"visibility":"private","parentId":None})
                if not isinstance(created,dict): raise RuntimeError("Création à vérifier dans Paperclip.")
                issue_id=created.get("id")
            if not isinstance(issue_id,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,100}",issue_id):
                raise RuntimeError("Identifiant de tâche Paperclip invalide.")
            old={"base":self.base,"company":self.company,"id":issue_id}
            write_json(mapping,old)
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}",issue_id):
            raise ValueError("Identifiant de tâche invalide.")
        if old.get("snapshot")!=snapshot:
            self.request("PATCH","/issues/"+issue_id,{"description":payload["description"],"status":payload["status"]})
            old["snapshot"]=snapshot;write_json(mapping,old)
        return issue_id

def snapshot(p):
    s=load(p); phase=s["phase"]; pending=s.get("pending")
    state,label={
        "preparation":("todo","Préparation à lancer"),
        "a_valider":("in_review","Documents à valider"),
        "valide":("todo","Documents approuvés ; production à lancer"),
        "resultat_a_verifier":("in_review","Production à vérifier"),
        "termine":("done","Production approuvée par le réalisateur")
    }.get(phase,("blocked","État inconnu"))
    if phase=="termine" and not validated(p):state,label="blocked","Validation modifiée ; vérification requise"
    if pending:
        state,label="in_progress","Attente de Muse.ai : "+pending["phase"]
        try:
            result=json.loads((Path(pending["folder"])/pending["id"]/"status.json").read_text(encoding="utf-8"))
            if result.get("id")==pending["id"] and result.get("state") in ("blocked","failed"):
                state,label="blocked","Muse.ai signale un blocage ; détails dans ÉBOULÉ STUDIO"
        except (OSError,ValueError,TypeError):pass
    return {"status":state,"description":f"Atelier : {s['atelier']}\nÉtape : {label}\nCorrections préparatoires : {len(s.get('corrections',[]))}\nCorrections production : {len(s.get('corrections_production',[]))}\nExécution : Muse.ai pour les missions générales ; VoiceStudio local pour le clonage vocal sur demande. Validation humaine dans ÉBOULÉ STUDIO. Aucun document source dans Paperclip."}
