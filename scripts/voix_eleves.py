"""Bibliothèque privée d'enregistrements d'élèves : lecture et montage, jamais clonage."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import wave
from zipfile import BadZipFile, ZipFile
import voix_privee
import comfy_studio as storage

MAX_PACK = 20 * 1024 * 1024
CATEGORIES = ("Non renseigné", "Fille", "Garçon")

def root():
    return voix_privee.root() / "enregistrements-eleves"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def folder(key):
    if not isinstance(key, str) or not re.fullmatch(r"VE-[0-9a-f]{16}", key):
        raise ValueError("Identifiant vocal invalide.")
    return root() / key

def metrics(data):
    from array import array
    import math, sys
    with wave.open(io.BytesIO(data), "rb") as w:
        if (w.getnchannels(), w.getframerate(), w.getsampwidth(), w.getcomptype()) != (1, 24000, 2, "NONE"):
            raise ValueError("WAV PCM16 mono 24 kHz requis.")
        count = w.getnframes()
        if not 1 <= count / 24000 <= 120:
            raise ValueError("Enregistrement de 1 à 120 secondes requis.")
        samples = array("h", w.readframes(count))
    if len(samples) != count:
        raise ValueError("WAV incomplet.")
    if sys.byteorder == "big":
        samples.byteswap()
    rms = math.sqrt(sum(int(s)**2 for s in samples) / len(samples)) / 32768
    if rms < .002:
        raise ValueError("Enregistrement silencieux ou niveau insuffisant.")
    return {"duree_secondes":round(count / 24000, 3),
            "rms_dbfs":round(20 * math.log10(rms), 2),
            "part_ecretee":round(sum(abs(s)>=32760 for s in samples)/len(samples), 6)}

def read(key):
    d = folder(key)
    if d.is_symlink(): raise ValueError("Profil invalide.")
    meta = d / "profil.json"
    audio = d / "enregistrement.wav"
    original = d / "original.mp4"
    if any(p.is_symlink() or not p.is_file() for p in (meta,audio,original)):
        raise ValueError("Enregistrement absent.")
    r = json.loads(meta.read_text(encoding="utf8"))
    if (r.get("id") != key or r.get("usage") != "lecture_originale_seulement"
            or digest(audio.read_bytes()) != r.get("wav_sha256")
            or digest(original.read_bytes()) != r.get("original_sha256")):
        raise ValueError("Intégrité du profil non conforme.")
    return r, audio

def catalogue():
    rows = []
    for d in sorted(root().glob("VE-*")):
        try:
            r, _ = read(d.name)
            rows.append({**{k:r[k] for k in ("id","nom","categorie","mesures","autorisation","usage")}, "personnage":r.get("personnage","À attribuer"), "nb_sequences":len(r.get("segments",[]))})
        except (ValueError, OSError, KeyError, TypeError):
            continue
    return sorted(rows, key=lambda r: (r["nom"],r["id"]))

def choices():
    return [(r["nom"]+" — "+r["personnage"]+" — "+r["categorie"],r["id"]) for r in catalogue()]

def import_pack(source):
    path = Path(source or "")
    if not path.is_file() or path.stat().st_size > MAX_PACK:
        raise ValueError("Archive privée ZIP de 20 Mio maximum requise.")
    try:
        with ZipFile(path) as z:
            entries = z.infolist()
            if len(entries)>81 or sum(x.file_size for x in entries)>MAX_PACK or len({x.filename for x in entries})!=len(entries):
                raise ValueError("Archive invalide ou trop volumineuse.")
            manifest = json.loads(z.read("manifest.json"))
            profiles = manifest.get("profiles")
            casting = validate_casting(manifest.get("casting"))
            if manifest.get("schema") != 1 or not isinstance(profiles,list) or not 1<=len(profiles)<=40:
                raise ValueError("Manifeste invalide.")
            expected = {"manifest.json"}
            loaded = {}
            assigned = set()
            for row in profiles:
                key = row["id"]; folder(key)
                if key in loaded: raise ValueError("Profil en double.")
                nom = row["nom"]
                if not isinstance(nom,str) or not 1 <= len(nom.strip()) <= 80: raise ValueError("Nom invalide.")
                original_name, wav_name = key+"/original.mp4",key+"/enregistrement.wav"
                expected.update((original_name,wav_name))
                original, audio = z.read(original_name), z.read(wav_name)
                if not original or digest(original)!=row["original_sha256"] or digest(audio)!=row["wav_sha256"] or key!="VE-"+digest(original)[:16]:
                    raise ValueError("Empreinte non conforme.")
                role = row.get("personnage", UNASSIGNED)
                if role != UNASSIGNED:
                    if not isinstance(role, str) or role not in casting["roles"] or role in assigned:
                        raise ValueError("Attribution de personnage invalide ou en double.")
                    assigned.add(role)
                loaded[key] = (nom.strip(), original, audio, metrics(audio), role)
            if set(z.namelist())!=expected: raise ValueError("Entrée ZIP inattendue.")
    except (BadZipFile, KeyError, TypeError, wave.Error) as exc:
        raise ValueError("Archive ou enregistrement invalide.") from exc
    root().mkdir(parents=True,exist_ok=True)
    # Validation intégrale avant écriture. Réimportation non destructive.
    existing = {}
    for key, (_,o,a,_,role) in loaded.items():
        if folder(key).exists():
            r,_ = read(key)
            if (r["original_sha256"],r["wav_sha256"]) != (digest(o),digest(a)):
                raise ValueError("Le profil existant est différent.")
            if role != UNASSIGNED:
                old_cast = r.get("casting", {})
                if old_cast.get("roles") and old_cast != casting:
                    raise ValueError("Le référentiel de casting existant est différent.")
                if r.get("personnage", UNASSIGNED) not in (UNASSIGNED, role):
                    raise ValueError("Attribution locale différente : corrigez-la explicitement avant réimportation.")
            existing[key] = r
        if role != UNASSIGNED:
            for other in catalogue():
                if other["id"] == key: continue
                rr,_ = read(other["id"])
                if rr.get("casting", {}).get("titre") == casting["titre"] and rr.get("personnage") == role:
                    raise ValueError("Ce personnage est déjà attribué à un autre profil.")
    count=0
    updated=0
    for key,(nom,original,audio,stats,role) in loaded.items():
        if key in existing:
            r = existing[key]
            if role != UNASSIGNED and r.get("personnage", UNASSIGNED) == UNASSIGNED:
                r["casting"] = casting
                r["personnage"] = role
                for segment in r.get("segments", []): segment["replique"] = ""
                storage.write_json(folder(key)/"profil.json", r)
                updated += 1
            continue
        with tempfile.TemporaryDirectory(dir=root()) as tmp:
            staged=Path(tmp)/"profil"; staged.mkdir()
            (staged/"original.mp4").write_bytes(original)
            (staged/"enregistrement.wav").write_bytes(audio)
            storage.write_json(staged/"profil.json",{
                "id":key,"nom":nom,"categorie":"Non renseigné","usage":"lecture_originale_seulement",
                "original_sha256":digest(original),"wav_sha256":digest(audio),"mesures":stats,
                "autorisation":False,"preuve_autorisation":"","personnage":role,
                "casting":casting,"segments":suggest_segments(audio)})
            os.rename(staged,folder(key))
            count+=1
    return f"{count} nouvel(aux) enregistrement(s), {len(loaded)-count} déjà présent(s), {updated} attribution(s) complétée(s). Aucun accès au clonage."

def rename(key,name,category):
    if not isinstance(name,str) or not 1<=len(name.strip())<=80 or category not in CATEGORIES:
        raise ValueError("Nom de 1 à 80 caractères et catégorie valide requis.")
    r,_=read(key); r.update(nom=name.strip(),categorie=category)
    storage.write_json(folder(key)/"profil.json",r)
    return "Profil mis à jour."

def authorize(key,proof,confirmed):
    if confirmed is not True or not isinstance(proof,str) or not 3<=len(proof.strip())<=300:
        raise ValueError("Accord du représentant légal pour cet usage et référence de l'autorisation requis.")
    r,_=read(key);r.update(autorisation=True,preuve_autorisation=proof.strip())
    storage.write_json(folder(key)/"profil.json",r)
    return "Réutilisation de l'enregistrement original autorisée pour le montage pédagogique."

def revoke(key,confirmed):
    if confirmed is not True: raise ValueError("Confirmez le retrait de l'autorisation.")
    r,_=read(key);r.update(autorisation=False,preuve_autorisation="")
    storage.write_json(folder(key)/"profil.json",r)
    return "Réutilisation bloquée ; les copies déjà exportées ne sont pas supprimées."

def preview(key):
    return str(read(key)[1])

def export_original(key):
    r,a=read(key)
    if r.get("autorisation") is not True or not r.get("preuve_autorisation"):
        raise ValueError("Autorisation du représentant légal non enregistrée.")
    return str(a)

SEGMENT_TYPES=("À qualifier","Parole / réponse","Lecture / énumération","Rire","Hésitation","Réaction joyeuse","Autre")
UNASSIGNED="À attribuer"

def suggest_segments(data):
    """Coupures sur pauses acoustiques ; aucune reconnaissance de phrase ou émotion."""
    import numpy as np
    with wave.open(io.BytesIO(data),"rb") as w:
        x=np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").astype(np.float64)/32768
    step=480
    db=np.array([20*np.log10(max(float(np.sqrt(np.mean(x[i:i+step]**2))),1e-8)) for i in range(0,len(x),step)])
    threshold=float(np.clip(np.percentile(db,15)+12,-50,-35))
    quiet=db<threshold
    edges=np.flatnonzero(np.diff(np.r_[False,quiet,False]))
    gaps=[(int(a)*step,min(int(b)*step,len(x))) for a,b in zip(edges[::2],edges[1::2]) if (b-a)*step>=.26*24000]
    ranges=[];cursor=0
    for a,b in gaps:
        if a>cursor:
            ranges.append((cursor,a))
        cursor=b
    if cursor<len(x): ranges.append((cursor,len(x)))
    # Conserver un peu de respiration à chaque extrémité, sans modifier la voix.
    result=[]
    for a,b in ranges:
        if b-a<.12*24000: continue
        a=max(0,a-2400);b=min(len(x),b+2400)
        if result and a<result[-1]["fin_s"]*24000:
            a=round(result[-1]["fin_s"]*24000)
        i=len(result)+1
        result.append({"id":f"S{i:02}","titre":f"Séquence {i:02}","categorie":"À qualifier",
            "debut_s":round(a/24000,4),"fin_s":round(b/24000,4),"texte":"","replique":"","origine":"pause acoustique"})
    if not result:
        result=[{"id":"S01","titre":"Séquence 01","categorie":"À qualifier","debut_s":0.0,
                 "fin_s":round(len(x)/24000,4),"texte":"","replique":"","origine":"enregistrement complet"}]
    return result

def validate_casting(value):
    if value is None: return {"titre":"","roles":{}}
    if not isinstance(value,dict) or not isinstance(value.get("titre"),str) or len(value["titre"])>160 or not isinstance(value.get("roles"),dict) or len(value["roles"])>40:
        raise ValueError("Référentiel de casting invalide.")
    seen=set()
    for name,lines in value["roles"].items():
        if not isinstance(name,str) or not 1<=len(name)<=80 or name==UNASSIGNED or not isinstance(lines,list) or len(lines)>100:
            raise ValueError("Rôle invalide.")
        for line in lines:
            if (not isinstance(line,dict) or set(line)!={"id","scene","texte"} or
                not isinstance(line["id"],str) or not re.fullmatch(r"VOIX_[0-9]{3}",line["id"]) or line["id"] in seen or
                not isinstance(line["scene"],str) or len(line["scene"])>160 or
                not isinstance(line["texte"],str) or len(line["texte"])>2000):
                raise ValueError("Réplique du casting invalide.")
            seen.add(line["id"])
    return value

def roles(key):
    r,_=read(key);return [UNASSIGNED,*r.get("casting",{}).get("roles",{})]

def assign(key,role):
    r,_=read(key)
    if role not in roles(key): raise ValueError("Sélectionnez un personnage du référentiel importé.")
    if role!=UNASSIGNED:
        for other in catalogue():
            if other["id"]==key: continue
            rr,_=read(other["id"])
            if rr.get("casting",{}).get("titre")==r.get("casting",{}).get("titre") and rr.get("personnage")==role:
                raise ValueError("Ce personnage est déjà attribué à un autre profil ; retirez d'abord son attribution.")
    if role!=r.get("personnage",UNASSIGNED):
        # Les liaisons réplique/personnage ne doivent jamais survivre à un changement de rôle.
        for s in r.get("segments",[]):s["replique"]=""
    r["personnage"]=role;storage.write_json(folder(key)/"profil.json",r)
    return "Personnage associé. Les paroles doivent toujours être vérifiées à l'écoute."

def segments(key):
    r,a=read(key)
    return r.get("segments") or suggest_segments(a.read_bytes())

def segment_choices(key):
    return [(f"{s['id']} — {s['titre']} ({s['debut_s']:.2f}–{s['fin_s']:.2f}s) — {s['categorie']}",s["id"]) for s in segments(key)]

def refs(key):
    r,_=read(key)
    return r.get("casting",{}).get("roles",{}).get(r.get("personnage",UNASSIGNED),[])

def segment(key,sid):
    result=next((s for s in segments(key) if s["id"]==sid),None)
    if result is None:raise ValueError("Séquence inconnue.")
    return result

def save_segment(key,sid,title,category,start,end,transcript,reply,confirmed):
    r,a=read(key)
    if not isinstance(title,str) or not 1<=len(title.strip())<=120 or category not in SEGMENT_TYPES:
        raise ValueError("Titre ou catégorie de séquence invalide.")
    if not isinstance(transcript,str) or len(transcript)>2000:
        raise ValueError("Transcription trop longue.")
    import math
    start,end=float(start),float(end)
    duration=r["mesures"]["duree_secondes"]
    if not (math.isfinite(start) and math.isfinite(end) and 0<=start<end<=duration+.001 and end-start>=.05):
        raise ValueError("Bornes de découpage invalides.")
    reply=reply or ""
    if reply and (confirmed is not True or reply not in {x["id"] for x in refs(key)}):
        raise ValueError("Écoutez et confirmez la concordance exacte de la réplique du personnage.")
    items=segments(key)
    if sid in ("",None,"NOUVELLE"):
        if len(items)>=150:raise ValueError("150 extraits maximum par enregistrement.")
        sid=f"S{max((int(s['id'][1:]) for s in items),default=0)+1:02}"
    elif not any(s["id"]==sid for s in items):
        raise ValueError("Séquence inconnue.")
    item={"id":sid,"titre":title.strip(),"categorie":category,"debut_s":round(start,4),
          "fin_s":round(end,4),"texte":transcript.strip(),"replique":reply,"origine":"découpage validé manuellement"}
    items=[s for s in items if s["id"]!=sid]+[item]
    r["segments"]=sorted(items,key=lambda s:(s["debut_s"],s["id"]))
    storage.write_json(folder(key)/"profil.json",r)
    return "Séquence enregistrée."

def clip_bytes(data,start,end):
    with wave.open(io.BytesIO(data),"rb") as w:
        lo=round(float(start)*w.getframerate());hi=min(w.getnframes(),round(float(end)*w.getframerate()))
        if not 0<=lo<hi:raise ValueError("Bornes invalides.")
        w.setpos(lo);frames=w.readframes(hi-lo);params=w.getparams()
    out=io.BytesIO()
    with wave.open(out,"wb") as w:
        w.setparams(params);w.writeframes(frames)
    return out.getvalue()

def preview_segment(key,sid):
    r,a=read(key);s=segment(key,sid)
    data=clip_bytes(a.read_bytes(),s["debut_s"],s["fin_s"])
    target=folder(key)/"extraits"
    if target.is_symlink():raise ValueError("Dossier non autorisé.")
    target.mkdir(exist_ok=True)
    # Nom stable, changements de bornes = nouvel extrait ; aucune substitution de contenu.
    path=target/(sid+"-"+digest(data)[:12]+".wav")
    if path.is_symlink():raise ValueError("Fichier non autorisé.")
    path.write_bytes(data)
    return str(path)

def export_segment(key,sid):
    export_original(key)
    return preview_segment(key,sid)
