"""Passerelle non destructive du catalogue vocal DEEG vers Éboulé Studio.
Les références audio ne sont jamais incluses dans le dépôt ou les sorties publiques.
"""
from pathlib import Path
import json
import os
import shutil
import tempfile
import wave
import creation as c
import projets_montage as pm
import comfy_studio as storage
import voix_privee as personal
from preparer_reference_video import preparer

LEGACY=Path(__file__).resolve().parents[1]/"profils_vocaux"/"catalogue.json"
PRIVATE={
    "tanguy":{"name":"Tanguy","engine":"Chatterbox V3","speed":85,"status":"essai à qualifier"},
    "voix-b":{"name":"Voix B","engine":"Chatterbox V3","speed":85,"status":"profil historique homologué"},
    "diane":{"name":"Diane Hervée","engine":"Chatterbox V3","speed":85,"status":"profil historique homologué"},
    "deeg-video":{"name":"Voix vidéo DEEG","engine":"Chatterbox V3","speed":85,"status":"expérimental"},
}


def root():
    return personal.root()/"heritage-deeg"


def meta(key):
    if key not in PRIVATE:
        raise ValueError("Profil historique inconnu.")
    return root()/(key+".json")


def resolve(key):
    record=json.loads(meta(key).read_text(encoding="utf8"))
    ref=root()/(key+".wav")
    if record.get("id")!=key or not record.get("consent") or not ref.is_file() or ref.is_symlink() or pm.digest(ref)!=record.get("sha256"):
        raise ValueError("Référence historique non autorisée, absente ou altérée.")
    return record,ref


def catalogue():
    old=json.loads(LEGACY.read_text(encoding="utf8"))["voix"]
    rows=[{"id":x["identifiant"],"nom":x["nom"],"moteur":x["moteur"],
           "historique":x["etat"],"disponibilite":"à vérifier dans le moteur existant",
           "reseau":x["moteur"]=="edge"} for x in old]
    for key,x in PRIVATE.items():
        available=False
        try:
            resolve(key);available=True
        except (OSError,ValueError,KeyError,TypeError):
            pass
        rows.append({"id":key,"nom":x["name"],"moteur":x["engine"],
                     "historique":x["status"],"debit_pct":x["speed"],
                     "disponibilite":"référence privée importée" if available else "référence privée à importer",
                     "reseau":False})
    return rows


def import_reference(key,source,rights,consent,expected=""):
    target_meta=meta(key)
    if not consent or not isinstance(rights,str) or not 3<=len(rights.strip())<=500:
        raise ValueError("Autorisation et provenance de la référence requises.")
    src=Path(source or "")
    if not src.is_file() or src.suffix.lower() not in {".wav",".mp3",".m4a",".mp4",".webm",".flac",".ogg"}:
        raise ValueError("Fichier de référence local requis.")
    if expected and pm.digest(src)!=expected.strip().lower():
        raise ValueError("Empreinte originale non conforme.")
    if target_meta.exists() or (root()/(key+".wav")).exists():
        raise ValueError("Profil déjà importé ; ne pas écraser une référence historique.")
    root().mkdir(parents=True,exist_ok=True)
    target=root()/(key+".wav")
    try:
        with tempfile.TemporaryDirectory(dir=root()) as tmp:
            ref=Path(tmp)/"reference.wav"
            if src.suffix.lower()==".wav":
                # Conserver les WAV historiques exactement, dont la référence B de 9,40 s.
                with wave.open(str(src),"rb") as w:
                    duration=w.getnframes()/w.getframerate()
                    if not 8<=duration<=30 or w.getnchannels() not in (1,2):
                        raise ValueError("Référence WAV de 8 à 30 secondes requise.")
                shutil.copyfile(src,ref)
            else:
                stats=preparer(src.resolve(),ref,0,10)
                duration=stats["duree_secondes"]
                if duration<9 or stats["part_ecretee"]>.02:
                    raise ValueError("Référence trop courte ou saturée.")
            os.replace(ref,target)
        storage.write_json(target_meta,{"id":key,"name":PRIVATE[key]["name"],
          "consent":True,"rights":rights.strip(),"speed":PRIVATE[key]["speed"],
          "sha256":pm.digest(target),"source_sha256":pm.digest(src),"duration":duration,
          "status":"importée ; essai vocal à vérifier"})
    except Exception:
        target.unlink(missing_ok=True)
        raise
    return "Référence importée sans écrasement. Conserver le profil et vérifier un essai à l'écoute."


def revoke(key,confirm):
    if not confirm:
        raise ValueError("Confirmez le retrait de cette référence.")
    meta(key).unlink(missing_ok=True)
    (root()/(key+".wav")).unlink(missing_ok=True)
    return "Référence retirée du catalogue historique local."
