"""Régie de production : liaison explicite des lots cinéma et activités approuvés.
Aucune soumission neuronale automatique ; montage par phase, reprise et révision ciblée.
"""
import json
from pathlib import Path
import directeur_pedagogique as dr
import scenarisation_pedagogique as s
import cinema_agents as cinema
import activites_classe as act
import capsule_pedagogique as cap
import qualification_pedagogique as qual
import parcours_apprenant as learn
import projets_montage as pm
import comfy_studio as storage

def path(key,mission):return dr.root(key)/(pm.checked(mission)+".production.json")
def save(r):storage.write_json(path(r["project"],r["mission"]),r)
def context(key,mission):
    x=dr.read(key,mission);dr.verify_project(x)
    if x["state"]!="preproduction_validee":raise ValueError("Préproduction validée requise.")
    story=s.read_storyboard(key,x["story_path"])
    return x,story

def read(key,mission):
    d,story=context(key,mission)
    r=json.loads(path(key,mission).read_text(encoding="utf8"))
    if r["project"]!=key or r["mission"]!=mission or r["storyboard_sha256"]!=pm.digest(d["story_path"]) or r["fiche_sha256"]!=story["fiche_sha256"]:
        raise ValueError("Régie périmée ou incohérente.")
    return r,d,story

def initialize(key,mission,voices,portraits,profile,consent):
    if consent is not True:raise ValueError("Autorisez les voix adultes et portraits fictifs ou autorisés.")
    with dr.locked(key):
        d,story=context(key,mission)
        if path(key,mission).exists():raise ValueError("Régie existante : reprendre au lieu de recréer.")
        if len(voices or [])!=3 or len(set(voices))!=3 or len(portraits or [])!=3:
            raise ValueError("Trois voix distinctes et trois portraits requis.")
        if {"personnelle","personnelle-animation"}<=set(voices):raise ValueError("Les deux styles personnels représentent le même locuteur.")
        if profile not in cinema.profiles() or cinema.comfy.profile(profile).get("purpose")=="dance":
            raise ValueError("Profil cinéma compatible requis.")
        from PIL import Image
        refs=[]
        for source in portraits:
            source=Path(source).resolve(strict=True)
            if not 0<source.stat().st_size<=20*1024**2:raise ValueError("Portrait trop volumineux.")
            with Image.open(source) as im:
                if im.format not in ("PNG","JPEG","WEBP") or max(im.size)>4096:raise ValueError("Portrait incompatible.")
                im.verify()
            refs.append(pm.store(source))
        if len({a.split(".")[0] for a in refs})!=3:raise ValueError("Portraits distincts requis.")
        voice_sha=[cinema.fingerprint(k) for k in voices]
        if len(set(voice_sha))!=3:raise ValueError("Références vocales distinctes requises.")
        phases={}
        for n in sorted({v["phase"] for v in story["shots"]}):
            s.spoken_batch(key,d["story_path"],n)
            phases[str(n)]={"cinema":None,"activities":{},"history":[]}
        r={"project":key,"mission":mission,"storyboard_sha256":pm.digest(d["story_path"]),"fiche_sha256":story["fiche_sha256"],
           "voices":list(voices),"voice_sha":voice_sha,"portraits":refs,"profile":profile,
           "profile_sha":pm.digest(cinema.comfy.root()/"profils"/(profile+".json")),"phases":phases,"releases":[]}
        save(r);return r

def phase_record(r,n):
    if type(n) not in (int,float) or int(n)!=n or str(int(n)) not in r["phases"]:raise ValueError("Phase inconnue.")
    return r["phases"][str(int(n))]

def verify_lot(r,d,n,job):
    x=cinema.read(job)
    if x.get("brief")!=s.cinema_brief(r["project"],d["story_path"],n) or x.get("scripted_lines")!=s.spoken_batch(r["project"],d["story_path"],int(n)) or x.get("voices")!=r["voices"] or x.get("refs")!=r["voice_sha"] or x.get("portraits")!=r["portraits"] or x.get("profile")!=r["profile"] or x.get("profile_sha")!=r["profile_sha"]:
        raise ValueError("Lot cinéma incompatible avec la fiche ou la distribution fixée.")
    return x

def prepare_cinema(key,mission,n,consent):
    if consent is not True:raise ValueError("Autorisez la préparation du lot, sans lancer le calcul.")
    with dr.locked(key):
        r,d,_=read(key,mission);p=phase_record(r,n)
        if p["cinema"]=="creation_incertaine":raise ValueError("Vérifiez les missions cinéma avant de rattacher un lot existant.")
        if p["cinema"]:
            verify_lot(r,d,n,p["cinema"]);return p["cinema"]
        if [cinema.fingerprint(k) for k in r["voices"]]!=r["voice_sha"] or pm.digest(cinema.comfy.root()/"profils"/(r["profile"]+".json"))!=r["profile_sha"]:
            raise ValueError("Voix ou profil modifiés.")
        portraits=[pm.resolve_asset(v) for v in r["portraits"]]
        p["cinema"]="creation_incertaine";save(r)
        job=s.cinema_batch(key,d["story_path"],int(n),r["voices"],portraits,r["profile"],True)
        verify_lot(r,d,n,job);p["cinema"]=job;save(r);return job

def invalidate(p):
    if p.get("montage"):
        p["history"].append({"montage":p.pop("montage"),"avis":p.pop("avis",None)})

def attach_cinema(key,mission,n,job,consent):
    if consent is not True:raise ValueError("Confirmez le rattachement ou le remplacement du lot.")
    with dr.locked(key):
        r,d,_=read(key,mission);p=phase_record(r,n)
        verify_lot(r,d,n,job)
        if p["cinema"]!=job:
            invalidate(p);p["cinema"]=job;save(r)
        return job

def attach_activity(key,mission,job,consent):
    if consent is not True:raise ValueError("Confirmez le rattachement du plan approuvé.")
    with dr.locked(key):
        r,d,story=read(key,mission);x=act.read(key,job)
        shot=next((v for v in story["shots"] if v["id"]==x["shot"] and v["kind"]!="parole"),None)
        if not shot or x["state"]!="valide" or x["storyboard_sha256"]!=r["storyboard_sha256"] or x["phase"]!=shot["phase"] or x["frames"]!=shot["frames"]:
            raise ValueError("Plan non approuvé ou hors storyboard.")
        pm.resolve_asset(x["video"])
        p=phase_record(r,shot["phase"]);k=str(shot["id"])
        if p["activities"].get(k)!=job:
            invalidate(p);p["activities"][k]=job;save(r)
        return shot["id"]

def mounted(p):
    if not p.get("montage"):raise ValueError("Phase non montée.")
    m=p["montage"]
    for k in ("video","srt","report"):
        if pm.digest(m[k])!=m[k+"_sha"]:raise ValueError("Livrable modifié ou manquant.")
    return m

def assemble(key,mission,n,consent):
    if consent is not True:raise ValueError("Autorisez le montage local.")
    with dr.locked(key):
        r,d,story=read(key,mission);p=phase_record(r,n)
        if p.get("montage"):return mounted(p)
        if not p["cinema"] or p["cinema"]=="creation_incertaine" or verify_lot(r,d,n,p["cinema"])["state"]!="valide":
            raise ValueError("Lot cinéma à approuver.")
        clips=[]
        for shot in story["shots"]:
            if shot["phase"]!=int(n) or shot["kind"]=="parole":continue
            k=str(shot["id"])
            if k not in p["activities"]:raise ValueError("Plan d'activité manquant : "+k)
            x=act.read(key,p["activities"][k])
            if x["state"]!="valide" or x["shot"]!=shot["id"] or x["storyboard_sha256"]!=r["storyboard_sha256"]:
                raise ValueError("Plan d'activité non conforme.")
            clips.append(pm.resolve_asset(x["video"]))
        video,sub,report,proof=cap.assemble(key,d["story_path"],int(n),p["cinema"],clips,False,True)
        m={"video":video,"srt":sub,"report":proof}
        m.update({k+"_sha":pm.digest(v) for k,v in list(m.items())})
        p["montage"]=m;save(r);return m

def review(key,mission,n,notes,checks,consent):
    with dr.locked(key):
        r,d,_=read(key,mission);p=phase_record(r,n);m=mounted(p)
        result,proof=qual.review(key,d["story_path"],m["video"],m["report"],notes,checks,consent)
        p["avis"]={"state":result["state"],"path":proof,"sha256":pm.digest(proof),"video_sha":m["video_sha"]};save(r)
        return result,proof

def publish(key,mission,consent):
    if consent is not True:raise ValueError("Confirmez l'approbation de la leçon complète.")
    with dr.locked(key):
        r,d,_=read(key,mission);films=[];reports=[];signature=[]
        for n in sorted(r["phases"],key=int):
            p=r["phases"][n];m=mounted(p);a=p.get("avis")
            if not a or a["state"]!="avis_operateur_favorable" or a["video_sha"]!=m["video_sha"] or pm.digest(a["path"])!=a["sha256"]:raise ValueError("Phase non qualifiée : "+n)
            films.append(m["video"]);reports.append(m["report"]);signature.append([m["video_sha"],a["sha256"]])
        for old in r["releases"]:
            if old["signature"]==signature:return learn.load(key,old["id"])
        result=learn.publish(key,d["story_path"],d["bank"],films,reports,True)
        r["releases"].append({"id":result["id"],"signature":signature});save(r);return result

def status(key,mission):
    r,d,story=read(key,mission);rows=[]
    for n,p in sorted(r["phases"].items(),key=lambda v:int(v[0])):
        needed=sum(v["phase"]==int(n) and v["kind"]!="parole" for v in story["shots"])
        job=p["cinema"];cin="à préparer"
        if job=="creation_incertaine":cin="à vérifier"
        elif job:cin=verify_lot(r,d,int(n),job)["state"]
        rows.append([int(n),cin,f"{len(p['activities'])}/{needed}", "montée" if p.get("montage") else "à monter",p.get("avis",{}).get("state","à examiner")])
    return rows
