"""Agent vocal : sélection déterministe, tests techniques, écoute finale.
Aucune mesure acoustique n'est présentée comme une preuve d'identité.
"""
import math
import re
import unicodedata
import subprocess
from pathlib import Path
import numpy as np
import creation as c
import casting_heritage as cast
import voix_privee as v
import styles_voix as styles
import controle_paroles as lyrics
import transcription as asr
import comfy_studio as storage

SAMPLES=[
    ("comparatif-calme","calme","Bienvenue dans notre studio. Aujourd'hui, nous allons découvrir ensemble de nouvelles possibilités."),
    ("comparatif-animation","animation","Bienvenue dans notre studio. Aujourd'hui, nous allons découvrir ensemble de nouvelles possibilités."),
    ("narration","calme","La philosophie nous invite à interroger nos certitudes. Apprendre à penser, c'est examiner les raisons de nos jugements."),
    ("jeu","animation","Bienvenue à Philo Citations Challenge ! Êtes-vous prêts ? Attention, voici la première question ! À vous de jouer !"),
    ("dialogue","calme","Je comprends votre point de vue. Mais dites-moi, pourquoi devrions-nous renoncer à chercher la vérité ?"),
]

def normalized(text):
    return "".join(x for x in unicodedata.normalize("NFKD",str(text).casefold()) if not unicodedata.combining(x))

def choose(brief, requested="auto"):
    if requested in styles.STYLES:
        return requested
    if requested!="auto":
        raise ValueError("Style vocal inconnu.")
    text=normalized(brief)
    # Conservative explicit intent, not general semantic classification.
    if re.search(r"\b(calme|posee?|documentaire|narration|meditation)\b",text):
        return "calme"
    if re.search(r"\b(animateur|animatrice|jeu|quiz|competition|publicitaire|dynamique|challenge|tournoi)\b",text):
        return "animation"
    return "calme"

def key_for(brief,requested="auto"):
    style=choose(brief,requested)
    v.preferred(style) # Never silently switch to the other voice.
    return "personnelle-animation" if style=="animation" else "personnelle"

def acoustic(path):
    p=subprocess.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe",
                      "-i",str(Path(path).resolve(strict=True)),"-t","121","-vn","-ac","1","-ar","16000",
                      "-f","f32le","-"],capture_output=True,check=True,timeout=120)
    x=np.frombuffer(p.stdout,dtype="<f4").astype(np.float64)
    if len(x)<1600 or len(x)>120*16000 or not np.isfinite(x).all():
        raise ValueError("Audio vide, non valide ou trop long.")
    rms=float(np.sqrt(np.mean(x*x)))
    peaks=float(np.mean(np.abs(x)>=.999))
    # Estimate pitch only for voiced, periodic windows; not speaker recognition.
    pitch=[]
    for i in range(0,len(x)-640,320):
        y=x[i:i+640]
        y=y-y.mean()
        if np.sqrt(np.mean(y*y))<.008:
            continue
        y=y*np.hanning(len(y))
        ac=np.correlate(y,y,mode="full")[len(y)-1:]
        if ac[0]<=0:
            continue
        lo,hi=40,229
        idx=np.flatnonzero((ac[lo:hi]>ac[lo-1:hi-1])&(ac[lo:hi]>=ac[lo+1:hi+1]))+lo
        idx=idx[ac[idx]/ac[0]>=.55]
        if len(idx):
            best=float(np.max(ac[idx]))
            lag=next(j for j in idx if ac[j]>=.9*best)
            pitch.append(16000/lag)
    return {"duration":round(len(x)/16000,3),
            "rms_dbfs":round(20*math.log10(max(rms,1e-12)),2),
            "clipping_fraction":round(peaks,6),
            "pitch_median_hz":round(float(np.median(pitch)),1) if pitch else None,
            "pitch_iqr_hz":round(float(np.percentile(pitch,75)-np.percentile(pitch,25)),1) if len(pitch)>=5 else None,
            "voiced_windows":len(pitch)}

def inspect(audio,style,text,model=None):
    source=acoustic(v.preferred(style))
    sample=acoustic(audio)
    warnings=[]
    if sample["rms_dbfs"]< -45: warnings.append("Niveau très faible.")
    if sample["clipping_fraction"]>.005: warnings.append("Écrêtage possible.")
    if sample["voiced_windows"]<5: warnings.append("Trop peu de fenêtres périodiques.")
    result={"style":style,"reference":source,"synthese":sample,
            "alertes":warnings,"controle_technique":"a_corriger" if warnings else "sans_alerte",
            "identite_et_expressivite":"ecoute_humaine_requise","prononciation":"non_mesuree"}
    if model:
        result["transcription"]=lyrics.review(audio,text,model)
        result["prononciation"]="concordance_lexicale_indicative"
    return result

def qualify(consent,model=None):
    if not consent:
        raise ValueError("Confirmez la génération locale avec vos références.")
    for style in styles.STYLES:
        v.preferred(style)
    if model:
        asr.model_path(model)
    results=[]
    files=[]
    for name,style,text in SAMPLES:
        key=key_for(text,style)
        for attempt in range(2):
            audio=cast.speak(key,text,True)
            report=inspect(audio,style,text,model)
            if report["controle_technique"]=="sans_alerte": break
        results.append({"essai":name,"texte":text,"audio":audio,"tentatives":attempt+1,**report})
        files.append(audio)
    report={"essais":results,"etat":"a_ecouter","chant":"non_qualifie : moteur et reference chantee a tester",
            "note":"Pas de score de ressemblance biométrique ni homologation automatique. Les alertes techniques déclenchent au plus une nouvelle synthèse."}
    target=c.destination("qualification-voix","json")
    storage.write_json(target,report)
    return report,files,str(target)
