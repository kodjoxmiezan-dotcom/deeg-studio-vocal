"""Activités structurées validées, distinctes des QCM existants."""
import json
from uuid import uuid4
import studio_pedagogique as p
import scenarisation_pedagogique as s
import comfy_studio as storage
import projets_montage as pm

ITEM=p.obj({"type":{"type":"string","enum":["appariement","ordre","texte_a_completer"]},
 "question":p.st(1000),"items":p.arr(p.st(400),2,8),"reponses":p.arr(p.st(400),2,8),
 "feedback":p.st(1200),"extrait_cours":p.st(1000)})
SCHEMA=p.obj({"activites":p.arr(ITEM,2,8)})

def checked(data,course):
    if not isinstance(data,dict) or set(data)!={"activites"} or not isinstance(data["activites"],list) or not 2<=len(data["activites"])<=8:
        raise ValueError("Deux à huit activités requises.")
    for x in data["activites"]:
        if not isinstance(x,dict) or set(x)!=set(ITEM["required"]):raise ValueError("Activité incomplète.")
        for k,n in (("question",1000),("feedback",1200),("extrait_cours",1000)):p.text(x[k],n,k)
        if x["type"] not in ("appariement","ordre","texte_a_completer"):raise ValueError("Type inconnu.")
        a,b=x["items"],x["reponses"]
        if not isinstance(a,list) or not isinstance(b,list) or not 2<=len(a)==len(b)<=8:raise ValueError("Listes non correspondantes.")
        for seq in (a,b):
            for v in seq:p.text(v,400,"élément")
            if len({p.norm(v).casefold() for v in seq})!=len(seq):raise ValueError("Éléments répétés.")
        if x["type"]=="texte_a_completer" and any(v.count("___")!=1 for v in a):raise ValueError("Un seul blanc ___ par phrase requis.")
        if x["type"]=="ordre" and set(a)!=set(b):raise ValueError("L'ordre attendu doit réutiliser les mêmes éléments.")
        if p.norm(x["extrait_cours"]) not in p.norm(course):raise ValueError("Appui documentaire absent.")
    return data

def generate(key,model,count):
    r=s.approved(key)
    if int(count)!=count or not 2<=count<=8:raise ValueError("Nombre invalide.")
    data=p.ask(model,SCHEMA,"Propose des activités variées : appariement (items à gauche, réponses correspondantes à droite), ordre (items mélangés et réponses dans l'ordre attendu), texte à compléter (items = phrases à un seul blanc marqué ___, réponses = mots attendus dans le même ordre). Aucune ambiguïté, feedback explicatif, extrait exact du cours. Pour chaque activité, deux à huit éléments et réponses distincts.",{"cours":r["content"]["cours"],"fiche":r["approved"],"niveau":r["level"],"nombre":int(count)})
    checked(data,r["content"]["cours"])
    if len(data["activites"])!=count:raise ValueError("Nombre incorrect.")
    return json.dumps(data,ensure_ascii=False,indent=2)

def approve(key,raw,consent):
    if consent is not True:raise ValueError("Validation pédagogique requise.")
    r=s.approved(key);data=checked(json.loads(raw),r["content"]["cours"]);bank=uuid4().hex
    storage.write_json(p.folder(key)/"activites-structurees"/(bank+".json"),{"id":bank,"project":key,"fiche_sha256":s.fingerprint(r),**data})
    return bank

def load(key,bank):
    r=s.approved(key);x=json.loads((p.folder(key)/"activites-structurees"/(pm.checked(bank)+".json")).read_text(encoding="utf8"))
    if x["id"]!=bank or x["project"]!=key or x["fiche_sha256"]!=s.fingerprint(r):raise ValueError("Banque périmée.")
    return checked({"activites":x["activites"]},r["content"]["cours"])["activites"]
