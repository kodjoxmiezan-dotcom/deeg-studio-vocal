"""Banque d'exercices locale, validée par l'enseignant avant utilisation."""
import json
from uuid import uuid4
from pathlib import Path
import studio_pedagogique as p
import scenarisation_pedagogique as s
import projets_montage as pm
import comfy_studio as storage
import random

ITEM=p.obj({"type":{"type":"string","enum":["qcm","vrai_faux"]},"question":p.st(800),
            "options":p.arr(p.st(400),2,4),"correct":{"type":"integer","minimum":0,"maximum":3},
            "feedback":p.st(1000),"extrait_cours":p.st(1000)})
SCHEMA=p.obj({"exercices":p.arr(ITEM,2,12)})
def checked(x,course):
    if not isinstance(x,dict) or set(x)!={"exercices"} or not isinstance(x["exercices"],list) or not 2<=len(x["exercices"])<=12:raise ValueError("Deux à douze exercices requis.")
    questions=set()
    for e in x["exercices"]:
        if not isinstance(e,dict) or set(e)!=set(ITEM["required"]):raise ValueError("Exercice incomplet.")
        for k,n in (("question",800),("feedback",1000),("extrait_cours",1000)):p.text(e[k],n,k)
        if p.norm(e["question"]).casefold() in questions:raise ValueError("Question répétée.")
        questions.add(p.norm(e["question"]).casefold())
        opts=e["options"]
        if not isinstance(opts,list) or len(opts)!=(2 if e["type"]=="vrai_faux" else 4) or e["type"] not in ("vrai_faux","qcm"):raise ValueError("Options non conformes.")
        for v in opts:p.text(v,400,"option")
        if len({p.norm(v).casefold() for v in opts})!=len(opts):raise ValueError("Options répétées.")
        if e["type"]=="vrai_faux" and set(opts)!={"Vrai","Faux"}:raise ValueError("Vrai/Faux requis.")
        if type(e["correct"]) is not int or not 0<=e["correct"]<len(opts):raise ValueError("Index de réponse invalide.")
        if p.norm(e["extrait_cours"]) not in p.norm(course):raise ValueError("Appui documentaire absent.")
    return x

def generate(key,model,count):
    r=s.approved(key)
    if int(count)!=count or not 2<=count<=12:raise ValueError("Nombre d'exercices invalide.")
    x=p.ask(model,SCHEMA,"Crée des QCM à quatre options et des vrai/faux à deux options (Vrai, Faux). Une seule réponse juste par exercice. Varie les raisonnements et les positions des réponses ; feedback explicatif et extrait exact du cours. Ne pose pas de question extérieure au contenu validé. Adresse-toi à un seul élève à la deuxième personne du singulier (tu, te, ton, ta, tes), y compris dans les consignes, les questions, les indices, les feedbacks, les corrigés et les exercices de remédiation. Emploie l'impératif singulier (choisis, associe, complète, explique, justifie). Ne vouvoie pas l'élève. Conserve les citations et extraits du cours à l'identique.",{"cours":r["content"]["cours"],"fiche":r["approved"],"niveau":r["level"],"nombre":int(count)})
    checked(x,r["content"]["cours"])
    if len(x["exercices"])!=count:raise ValueError("Nombre d'exercices incorrect.")
    return json.dumps(x,ensure_ascii=False,indent=2)

def approve(key,raw,consent):
    if consent is not True:raise ValueError("Validation des réponses et feedbacks requise.")
    r=s.approved(key);x=checked(json.loads(raw),r["content"]["cours"])
    bank={"project":key,"fiche_sha256":s.fingerprint(r),"bank":uuid4().hex,"exercices":x["exercices"]}
    storage.write_json(p.folder(key)/"exercices"/(bank["bank"]+".json"),bank)
    return bank["bank"]

def load(key,bank):
    r=s.approved(key);x=json.loads((p.folder(key)/"exercices"/(pm.checked(bank)+".json")).read_text(encoding="utf8"))
    if x["project"]!=key or x["bank"]!=bank or x["fiche_sha256"]!=s.fingerprint(r):raise ValueError("Banque périmée ou non conforme.")
    checked({"exercices":x["exercices"]},r["content"]["cours"])
    return x

def start(key,bank):
    x=load(key,bank);rng=random.SystemRandom()
    order=list(range(len(x["exercices"])));rng.shuffle(order)
    return {"project":key,"bank":bank,"order":order,"position":0,"score":0,"answers":[]}

def question(state):
    x=load(state["project"],state["bank"])
    if state["position"]>=len(state["order"]):return None
    e=x["exercices"][state["order"][state["position"]]]
    return e["question"],e["options"]

def answer(state,option):
    x=load(state["project"],state["bank"])
    pos=state["position"]
    if pos>=len(state["order"]):raise ValueError("Exercice terminé.")
    e=x["exercices"][state["order"][pos]]
    if option not in e["options"]:raise ValueError("Choisis une réponse.")
    ok=e["options"][e["correct"]]==option
    state={**state,"position":pos+1,"score":state["score"]+int(ok),"answers":[*state["answers"],ok]}
    result={"correct":ok,"feedback":e["feedback"],"reponse_attendue":e["options"][e["correct"]],"extrait_cours":e["extrait_cours"]}
    return state,result
