"""Qualification of local asynchronous engines; never initiate paid APIs.
The operator selects a trusted installed graph and reviews the result.
Submission is durable before the call, collection cannot resubmit.
"""
import json
import re
import time
from pathlib import Path
from uuid import uuid4
from PIL import Image, ImageDraw
import creation as c
import comfy_studio as comfy
import projets_montage as pm
import ace_music_local as ace
import cinema_agents as cinema
import montage as m

KINDS={"ace":"audio","ace_step":"audio","wan":"video","infinite":"video"}
def root():return c.OUT.parent/"diagnostics-moteurs"/"taches"
def path(key):return root()/(pm.checked(key)+".json")
def read(key):
    p=path(key)
    if p.is_symlink() or p.stat().st_size>1024**2:raise ValueError("Rapport non valide.")
    r=json.loads(p.read_text(encoding="utf8"))
    if r.get("id")!=key or r.get("moteur") not in KINDS:raise ValueError("Rapport inconnu.")
    return r
def save(r):comfy.write_json(path(r["id"]),r)
def jobs():
    return sorted(p.stem for p in root().glob("*.json") if re.fullmatch("[a-f0-9]{32}",p.stem) and not p.is_symlink())

def profiles(kind):
    if kind not in KINDS or kind=="ace":return []
    found=[]
    for name in comfy.profiles():
        try:
            p=comfy.profile(name)
            if p["kind"]!=KINDS[kind]:continue
            if kind=="ace_step":
                if p.get("engine")=="ace_step" or "ace-step" in str(p.get("source","")).lower():found.append(name)
            elif p.get("engine")==kind and {"prompt","duration","reference","audio_reference"}<=set(p["bindings"]):
                found.append(name)
        except (OSError,ValueError,TypeError,KeyError):continue
    return found

def fixture_audio(kind):
    out=c.destination("qualification-entrees","wav")
    if kind=="infinite":
        import qualification_neurale as q
        speech,_=q.piper_speak(q.PHRASE,True)
        m.run(["ffmpeg","-nostdin","-v","error","-i",speech,"-t","5","-ar","48000","-ac","1","-c:a","pcm_s16le",str(out)])
    else:
        m.run(["ffmpeg","-nostdin","-v","error","-f","lavfi","-i","sine=frequency=440:sample_rate=48000","-t","5","-ac","1","-c:a","pcm_s16le",str(out)])
    return str(out)

def fixture_picture():
    # A fictional simple adult character, not a photograph of any person.
    im=Image.new("RGB",(512,512),"#d9e7dd");d=ImageDraw.Draw(im)
    d.ellipse((216,60,296,140),fill="#94603d",outline="#203c32",width=4)
    d.rounded_rectangle((200,140,312,300),radius=22,fill="#207c68")
    d.line((216,166,153,238,126,204),fill="#94603d",width=22)
    d.line((296,166,359,238,386,204),fill="#94603d",width=22)
    d.line((231,300,204,446),fill="#1e314c",width=37)
    d.line((281,300,307,446),fill="#1e314c",width=37)
    d.line((180,447,221,447),fill="#2b2726",width=22)
    d.line((289,447,332,447),fill="#2b2726",width=22)
    out=c.destination("qualification-entrees","png");im.save(out);return str(out)

def launch(kind,profile,consent=False):
    if consent is not True:raise ValueError("Autorisez l'essai local unique.")
    if kind not in KINDS:raise ValueError("Moteur non reconnu.")
    if kind!="ace" and profile not in profiles(kind):raise ValueError("Profil local dédié approuvé requis.")
    r={"id":uuid4().hex,"moteur":kind,"etat":"preparation","date_unix":time.time(),
       "profil":profile if kind!="ace" else None,"mode":"local","duree":5,
       "portee":"production_technique_sur_profil_declare","note":"Aucune qualité artistique ou identité de modèle certifiée."}
    if kind!="ace":
        r["profil_sha256"]=pm.digest(comfy.root()/"profils"/(profile+".json"))
        if not comfy.validate_profile(profile,"Local",True)["compatible_noeuds"]:
            raise ValueError("Nœuds du graphe absents.")
    save(r)
    img=fixture_picture() if kind in ("wan","infinite") else None
    audio=fixture_audio(kind) if kind in ("wan","infinite") else None
    r["etat"]="soumission_incertaine";save(r)
    try:
        if kind=="ace":
            job=ace.submit("Upbeat original instrumental piano and percussion, no vocals","",5,42)
        else:
            prompt=("A fictional illustrated adult dancing gently, fixed camera."
                    if kind=="wan" else "A fictional illustrated adult speaking in French, fixed camera."
                    if kind=="infinite" else "Original instrumental piano and percussion, no vocals")
            job=comfy.submit(profile,"Local",prompt,"",42,5,True,img,audio_reference=audio)
        r.update(etat="soumis",job=job);save(r)
    except Exception as e:
        r["erreur"]=type(e).__name__;save(r)
    return r,str(path(r["id"]))

def collect(key,consent=False):
    if consent is not True:raise ValueError("Autorisez la collecte locale.")
    r=read(key)
    if r["etat"]=="sortie_produite":return r,r["fichier"],str(path(key))
    if r["etat"] not in ("soumis","attente"):return r,None,str(path(key))
    kind=r["moteur"]
    try:
        if kind=="ace":
            f=ace.collect(r["job"]);files=[f] if f else []
        else:
            if pm.digest(comfy.root()/"profils"/(r["profil"]+".json"))!=r["profil_sha256"]:
                raise ValueError("Profil modifié, résultat non qualifiable.")
            msg,files=comfy.collect(r["job"],True)
            if not files and any(w in msg for w in ("échoué","incertaine","aucune sortie")):
                raise ValueError("Production non confirmée.")
        if not files:r["etat"]="attente";save(r);return r,None,str(path(key))
        if len(files)!=1:raise ValueError("Une sortie de qualification unique attendue.")
        f=Path(files[0]).resolve(strict=True)
        if not f.is_relative_to(c.OUT.resolve()) or f.stat().st_size>256*1024**2:raise ValueError("Sortie invalide.")
        if KINDS[kind]=="video":
            detail=cinema.check_clip(f,5)
            if cinema.probe(f,"video")>15:raise ValueError("Vidéo au-delà du test borné.")
        else:
            from qualification_voix import acoustic
            detail=acoustic(f)
            if not 4<=detail["duration"]<=20 or detail["rms_dbfs"]<-45:raise ValueError("Audio insuffisant.")
        r.update(etat="sortie_produite",fichier=str(f),sha256=pm.digest(f),octets=f.stat().st_size,
                 secondes=round(time.time()-r["date_unix"],2),details=detail)
        save(r);return r,str(f),str(path(key))
    except Exception as e:
        r.update(etat="echec",erreur=type(e).__name__);save(r)
        return r,None,str(path(key))

def seed_sample(consent=False):
    if consent is not True:raise ValueError("Autorisez cet essai synthétique local.")
    import qualification_neurale as q
    import chant_personnel as seed
    from qualification_voix import acoustic
    first,_=q.piper_speak("Bonjour, nous apprenons à chanter ensemble.",True)
    ref,_=q.piper_speak(q.PHRASE,True)
    start=time.monotonic()
    out=seed.convert_reference(first,ref,pm.digest(ref),15,True)
    info=acoustic(out)
    if info["rms_dbfs"]<-45 or info["duration"]<1:raise ValueError("Conversion non conforme.")
    from qualification_moteurs_cpu import evidence
    return evidence("seed",out,{"reference":"Piper synthétique",**info},start)[0],out
