"""Référence vocale privée et préférentielle, locale uniquement."""
from pathlib import Path
import json
import tempfile
import os
from uuid import uuid4
import creation as c
import comfy_studio as storage
from preparer_reference_video import preparer


def root():
    return c.OUT.parent/".voix-privees"


def enroll(source, consent):
    if not consent:
        raise ValueError("Confirmez qu'il s'agit de votre voix et autorisez son conditionnement local.")
    source=Path(source or "")
    if not source.is_file() or source.suffix.lower() not in {".wav",".mp3",".m4a",".aac",".flac",".ogg",".webm",".mp4"}:
        raise ValueError("Enregistrez ou importez votre voix.")
    folder=root()
    folder.mkdir(parents=True,exist_ok=True)
    key=uuid4().hex
    dst=folder/(key+".wav")
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        ref=Path(tmp)/"reference.wav"
        stats=preparer(source.resolve(),ref,0.0,10.0)
        if stats["duree_secondes"]<9.5:
            raise ValueError("Une référence claire d'au moins 10 secondes est nécessaire.")
        if stats["part_ecretee"]>.02:
            raise ValueError("Enregistrement saturé ; recommencez plus doucement.")
        os.replace(ref,dst)
    storage.write_json(folder/"profil.json",{"id":key,"consentement":True,
        "usage":"synthese_locale","nom":"Ma voix préférentielle","mesures":{
        "duree":float(stats["duree_secondes"]),"ecretage":float(stats["part_ecretee"])}})
    return "Référence locale enregistrée. Le clonage et la ressemblance restent à tester à l'écoute."


def preferred_legacy():
    import re
    p=root()/"profil.json"
    if not p.is_file():
        raise ValueError("Enregistrez votre voix préférentielle avant cette mission.")
    d=json.loads(p.read_text(encoding="utf8"))
    key=d.get("id","")
    if not d.get("consentement") or not re.fullmatch("[0-9a-f]{32}",key):
        raise ValueError("Profil vocal invalide.")
    src=root()/(key+".wav")
    if not src.is_file() or src.is_symlink():
        raise ValueError("Référence vocale absente.")
    return src


def preferred(style="calme"):
    import styles_voix
    return styles_voix.preferred(style)


def revoke():
    import styles_voix
    styles_voix.revoke(True)
    # Remove all enrolled references, not other audio output files.
    (root()/"profil.json").unlink(missing_ok=True)
    import re
    for p in root().glob("*.wav"):
        if re.fullmatch("[0-9a-f]{32}",p.stem):
            p.unlink()
    return "Références préférentielles retirées du studio. Les productions déjà exportées ne sont pas modifiées."
