"""Exercices complémentaires validés, sans notation automatique de réflexion libre."""
import json
from uuid import uuid4
import studio_pedagogique as p
import scenarisation_pedagogique as s
import projets_montage as pm
import comfy_studio as storage

ITEM=p.obj({"type":{"type":"string","enum":["appariement","classement","texte_a_completer","reflexion"]},
    "question":p.st(1000),"elements":p.arr(p.st(350),1,6),"solutions":p.arr(p.st(350),1,6),
    "feedback":p.st(1500),"extrait_cours":p.st(1000)})
SCHEMA=p.obj({"exercices":p.arr(ITEM,2,12)})

def check(x,course):
    if not isinstance(x,dict) or set(x)!={"exercices"} or not isinstance(x["exercices"],list) or not 2<=len(x["exercices"])<=12:raise ValueError("Deux à douze exercices requis.")
    seen=set()
    for e in x["exercices"]:
        if not isinstance(e,dict) or set(e)!=set(ITEM["required"]):raise ValueError("Exercice incomplet.")
        for k,n in (("question",1000),("feedback",1500),("extrait_cours",1000)):p.text(e[k],n,k)
        q=p.norm(e["question"]).casefold()
        if q in seen:raise ValueError("Question répétée.")
        seen.add(q)
        if p.norm(e["extrait_cours"]) not in p.norm(course):raise ValueError("Appui documentaire absent.")
        a,b=e["elements"],e["solutions"];kind=e["type"]
        if kind not in ("appariement","classement","texte_a_completer","reflexion") or not all(isinstance(v,list) and 1<=len(v)<=6 for v in (a,b)):raise ValueError("Type ou éléments non conformes.")
        for v in a+b:p.text(v,350,"élément")
        if kind=="appariement" and (not 2<=len(a)==len(b) or len(set(a))!=len(a) or len(set(b))!=len(b)):raise ValueError("Paires uniques requises.")
        if kind=="classement" and (not 2<=len(a)==len(b) or len(set(a))!=len(a) or sorted(a)!=sorted(b)):raise ValueError("Ordre complet des éléments requis.")
        if kind=="texte_a_completer" and (len(a)!=1 or a[0].count("___")!=len(b)):raise ValueError("Un emplacement ___ par solution.")
        if kind=="reflexion" and (len(a)!=1 or len(b)!=1):raise ValueError("Une consigne et un corrigé indicatif requis.")
    return x

def generate(key,model,count):
    r=s.approved(key)
    if int(count)!=count or not 2<=count<=12:raise ValueError("Nombre invalide.")
    x=p.ask(model,SCHEMA,"Crée des appariements (elements et solutions alignés), classements (elements mélangés, solutions dans l'ordre), textes à compléter (un texte elements[0] avec ___ pour chaque solution), et réflexions (une consigne et un corrigé indicatif, sans note automatique). Appui exact du cours. Ne dépasse pas la fiche. Nombre demandé. Adresse-toi à un seul élève à la deuxième personne du singulier (tu, te, ton, ta, tes), y compris dans les consignes, les questions, les indices, les feedbacks, les corrigés et les exercices de remédiation. Emploie l'impératif singulier (choisis, associe, complète, explique, justifie). Ne vouvoie pas l'élève. Conserve les citations et extraits du cours à l'identique.",{"cours":r["content"]["cours"],"fiche":r["approved"],"niveau":r["level"],"nombre":int(count)})
    check(x,r["content"]["cours"])
    if len(x["exercices"])!=count:raise ValueError("Nombre non conforme.")
    return json.dumps(x,ensure_ascii=False,indent=2)

def approve(key,raw,consent):
    if consent is not True:raise ValueError("Vérifiez les solutions et feedbacks.")
    r=s.approved(key);x=check(json.loads(raw),r["content"]["cours"])
    k=uuid4().hex
    storage.write_json(p.folder(key)/"exercices-complementaires"/(k+".json"),{"id":k,"project":key,"fiche_sha256":s.fingerprint(r),"exercices":x["exercices"]})
    return k

def load(key,bank):
    r=s.approved(key)
    x=json.loads((p.folder(key)/"exercices-complementaires"/(pm.checked(bank)+".json")).read_text(encoding="utf8"))
    if x["id"]!=bank or x["project"]!=key or x["fiche_sha256"]!=s.fingerprint(r):raise ValueError("Banque périmée.")
    return check({"exercices":x["exercices"]},r["content"]["cours"])["exercices"]
