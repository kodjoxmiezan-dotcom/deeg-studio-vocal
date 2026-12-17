"""Storyboard fidèle à la fiche validée, sans réécriture des répliques."""
import json
import math
import re
from pathlib import Path
from uuid import uuid4
import studio_pedagogique as p
import creation as c
import projets_montage as pm
import comfy_studio as storage

def fingerprint(r):
    import hashlib
    return hashlib.sha256(json.dumps(r["approved"],ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def approved(key):
    r=p.read(key)
    if r.get("state")!="fiche_validee" or not r.get("approved"):
        raise ValueError("Fiche pédagogique validée requise.")
    return r

def model_library():
    """Réutiliser uniquement les canevas déjà validés par l'enseignant."""
    result=[]
    for name,key in p.projects():
        try:r=approved(key)
        except (ValueError,OSError,KeyError):continue
        source=next(x for x in r["sources"] if x["role"]=="modele")
        result.append({"project":key,"title":name,"discipline":r["discipline"],"level":r["level"],
                       "rubriques":r["rubrics"],"source_sha256":source["sha256"]})
    return result

def reuse(key,title,course,consent,classrooms=None):
    r=approved(key)
    source=next(x for x in r["sources"] if x["role"]=="modele")
    return p.create(title,r["discipline"],r["level"],course,p.folder(key)/source["file"],consent,classrooms)

def split_words(value,limit=500):
    # Preserve text exactly when joined; split only between words.
    words=re.findall(r"\S+\s*",value)
    result=[];current=""
    for word in words:
        if len(word.rstrip())>limit:raise ValueError("Un mot dépasse la limite vocale.")
        if current and len((current+word).rstrip())>limit:
            result.append(current.rstrip());current=""
        current+=word
    if current.strip():result.append(current.rstrip())
    if not result:raise ValueError("Réplique vide.")
    return result

def storyboard(key,teacher,room,pace,thinking,consent):
    if consent is not True:raise ValueError("Validez la préparation de cette mise en scène.")
    r=approved(key)
    teacher=p.text(teacher,80,"enseignant")
    if teacher not in ("Enseignant","Enseignante"):raise ValueError("Choisissez le rôle enseignant ou enseignante.")
    pace=float(pace);thinking=float(thinking)
    if not math.isfinite(pace) or not 90<=pace<=180 or not math.isfinite(thinking) or not 3<=thinking<=30:
        raise ValueError("Débit ou temps de recherche hors limites.")
    rooms=[x for x in r["sources"] if x["role"]=="salle_classe"]
    if room and room not in [x["file"] for x in rooms]:raise ValueError("Référence de classe inconnue.")
    ref=next((x for x in rooms if x["file"]==room),None)
    shots=[];cursor=0
    def add(phase,role,kind,action,content,seconds,board=""):
        nonlocal cursor
        n=len(shots)+1
        duration=math.ceil(seconds*25)
        shots.append({"id":n,"phase":phase,"role":role,"kind":kind,"action":action,"texte":content,
                      "tableau":board,"start_frame":cursor,"frames":duration})
        cursor+=duration
    def speech(phase,role,action,content,board=""):
        for part in split_words(content):
            add(phase,role,"parole",action,part,max(2,len(part.split())*60/pace+.6),board)
    for i,x in enumerate(r["approved"]["phases"],1):
        speech(i,teacher,"Question précise aux élèves",x["question_enseignant"])
        add(i,"Élèves","recherche","Réflexion individuelle ou échanges, sans réponse révélée","",thinking)
        speech(i,"Élève A","Proposition partielle ou erronée",x["erreur_possible"])
        speech(i,teacher,"Relance et demande de justification",x["relance_enseignant"])
        add(i,"Élèves","recherche","Recherche collective guidée","",thinking)
        speech(i,"Élève B","Réponse construite",x["reponse_attendue"])
        add(i,"Élèves","activite","Activité prévue par la fiche",x["action_eleves"],thinking)
        speech(i,teacher,"Institutionnalisation de l'acquis",x["trace_ecrite"],x["trace_ecrite"])
        add(i,"Élèves","notes","Prise de notes au cahier",x["trace_ecrite"],max(thinking,len(x["trace_ecrite"].split())*60/30),x["trace_ecrite"])
        speech(i,teacher,"Consigne de l'exercice",x["exercice"])
        add(i,"Élèves","exercice","Temps de réalisation avant correction","",thinking)
        speech(i,teacher,"Correction guidée",x["corrige"])
    return {"schema":1,"project":key,"fiche_sha256":fingerprint(r),"title":r["title"],
            "discipline":r["discipline"],"level":r["level"],"room":ref,"teacher":teacher,
            "continuite":"Même salle, enseignant et élèves fictifs, uniformes adaptés au niveau et contexte ivoirien. Pas de changement arbitraire de visage, tenue ou décor.",
            "fps":25,"estimated_seconds":cursor/25,"shots":shots,"state":"storyboard_a_valider",
            "note":"Durées estimatives avant synthèse et montage. Les actions non parlées nécessitent un moteur vidéo distinct. Aucun film généré."}

def validate(key,raw,confirmed):
    if confirmed is not True:raise ValueError("Validation du storyboard requise.")
    x=json.loads(raw);r=approved(key)
    if x.get("project")!=key or x.get("fiche_sha256")!=fingerprint(r):raise ValueError("La fiche a changé.")
    # Reconstruct the pedagogical content; allow only camera-free timings through the initial settings.
    canonical=storyboard(key,x["teacher"],(x.get("room") or {}).get("file"),x["pace"],x["thinking"],True)
    canonical.update(pace=x["pace"],thinking=x["thinking"])
    if x!=canonical:raise ValueError("Storyboard modifié : reconstruire à partir de la fiche validée.")
    canonical["state"]="storyboard_valide"
    folder=p.folder(key)/"storyboards"
    target=folder/(uuid4().hex+".json")
    storage.write_json(target,canonical)
    return canonical,str(target)

def prepare(key,teacher,room,pace,thinking,consent):
    x=storyboard(key,teacher,room,pace,thinking,consent)
    x.update(pace=float(pace),thinking=float(thinking))
    return json.dumps(x,ensure_ascii=False,indent=2)

def read_storyboard(key,path):
    r=approved(key);src=Path(path).resolve(strict=True)
    if src.parent!=(p.folder(key)/"storyboards").resolve():raise ValueError("Storyboard hors projet.")
    x=json.loads(src.read_text(encoding="utf8"))
    if x.get("project")!=key or x.get("state")!="storyboard_valide" or x.get("fiche_sha256")!=fingerprint(r):raise ValueError("Storyboard non validé ou périmé.")
    expected=storyboard(key,x["teacher"],(x.get("room") or {}).get("file"),x["pace"],x["thinking"],True)
    expected.update(pace=x["pace"],thinking=x["thinking"],state="storyboard_valide")
    if x!=expected:raise ValueError("Storyboard altéré.")
    return x

def spoken_batch(key,path,phase):
    """Prepare one phase for the existing dialogue cinema engine, not the whole class film."""
    x=read_storyboard(key,path);phase=int(phase)
    shots=[s for s in x["shots"] if s["phase"]==phase and s["kind"]=="parole"]
    if not 2<=len(shots)<=12:raise ValueError("Le pilote cinéma accepte deux à douze répliques par lot ; scinder la phase dans la fiche.")
    voices={x["teacher"]:0,"Élève A":1,"Élève B":2}
    return [{"speaker":voices[s["role"]],"text":s["texte"]} for s in shots]


def cinema_brief(key,path,phase):
    x=read_storyboard(key,path)
    return f"Répliques de la phase {int(phase)} — {x['title'][:120]} · Projet {key} · Storyboard {pm.digest(path)}"

def cinema_batch(key,path,phase,voices,portraits,profile,consent):
    if consent is not True:raise ValueError("Confirmez les droits sur les voix adultes et les portraits fictifs ou autorisés.")
    import cinema_agents as cinema
    x=read_storyboard(key,path)
    if len(voices or [])!=3 or len(portraits or [])!=3:raise ValueError("Trois voix adultes autorisées et trois portraits requis : enseignant, élève A, élève B.")
    lines=spoken_batch(key,path,phase)
    return cinema.create_scripted(cinema_brief(key,path,phase),voices,portraits,profile,lines,True)
