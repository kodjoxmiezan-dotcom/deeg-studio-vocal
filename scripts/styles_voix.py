"""Deux styles vocaux personnels, avec import privé et contrôles d'intégrité."""
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import wave
from zipfile import ZipFile
import creation as c
import voix_privee as legacy
import comfy_studio as storage
from preparer_reference_video import qualite_audio

STYLES={"calme":"Éboulé Miezan — calme et posé","animation":"Éboulé Miezan — animateur de jeu"}
MAX=10*1024*1024

def root():
    return legacy.root()/"styles-personnels"

def digest(data):
    return hashlib.sha256(data).hexdigest()

def record(style):
    if style not in STYLES:
        raise ValueError("Style vocal personnel inconnu.")
    path=root()/style
    meta=json.loads((path/"profil.json").read_text(encoding="utf8"))
    ref=path/"reference.wav"
    if (meta.get("style")!=style or not meta.get("consentement") or not ref.is_file()
            or ref.is_symlink() or digest(ref.read_bytes())!=meta.get("reference_sha256")):
        raise ValueError("Référence vocale non autorisée ou altérée.")
    return meta,ref

def preferred(style="calme"):
    try:
        return record(style)[1]
    except FileNotFoundError:
        if style=="calme":
            return legacy.preferred_legacy()
        raise ValueError("Le profil animateur n'est pas encore importé.") from None

def available():
    found=[]
    for style,name in STYLES.items():
        try:
            preferred(style)
            found.append((name,style))
        except (OSError,ValueError,KeyError,TypeError):
            pass
    return found

def import_pack(source,consent):
    if not consent:
        raise ValueError("Confirmez que les deux références sont votre voix et autorisez la synthèse locale.")
    path=Path(source or "")
    if not path.is_file() or path.stat().st_size>MAX:
        raise ValueError("Pack ZIP local de 10 Mio maximum requis.")
    expected={"manifest.json","calme.m4a","calme.wav","animation.m4a","animation.wav"}
    with ZipFile(path) as z:
        entries=z.infolist()
        if len(entries)!=5 or set(z.namelist())!=expected or sum(x.file_size for x in entries)>MAX:
            raise ValueError("Composition du pack invalide.")
        manifest=json.loads(z.read("manifest.json"))
        if manifest.get("schema")!=1 or not isinstance(manifest.get("profiles"),list) or len(manifest["profiles"])!=2:
            raise ValueError("Manifeste invalide.")
        data={}
        for row in manifest["profiles"]:
            style=row.get("style")
            if style not in STYLES or style in data or row.get("original")!=style+".m4a" or row.get("reference")!=style+".wav":
                raise ValueError("Identifiant de profil invalide.")
            original=z.read(style+".m4a")
            ref=z.read(style+".wav")
            if digest(original)!=row.get("original_sha256") or digest(ref)!=row.get("reference_sha256"):
                raise ValueError("Empreinte SHA-256 non conforme.")
            with wave.open(io.BytesIO(ref),"rb") as w:
                if (w.getnchannels(),w.getframerate(),w.getsampwidth())!=(1,24000,2) or not 9.9<=w.getnframes()/24000<=10.1:
                    raise ValueError("Référence WAV incompatible.")
            data[style]=(row,original,ref)
    root().mkdir(parents=True,exist_ok=True)
    # Validate all entries before writing; never overwrite a prior profile.
    for style,(row,original,ref) in data.items():
        dest=root()/style
        if dest.exists():
            meta,_=record(style)
            if meta["reference_sha256"]!=row["reference_sha256"] or meta["original_sha256"]!=row["original_sha256"]:
                raise ValueError("Un profil différent existe déjà : "+style)
    for style,(row,original,ref) in data.items():
        dest=root()/style
        if dest.exists():
            continue
        with tempfile.TemporaryDirectory(dir=root()) as tmp:
            staged=Path(tmp)/style
            staged.mkdir()
            (staged/"original.m4a").write_bytes(original)
            (staged/"reference.wav").write_bytes(ref)
            stats=qualite_audio(staged/"reference.wav")
            storage.write_json(staged/"profil.json",{
                "style":style,"nom":STYLES[style],"consentement":True,
                "usage":"synthese_locale","reference_sha256":row["reference_sha256"],
                "original_sha256":row["original_sha256"],"mesures":stats,
                "qualification":"référence préparée ; ressemblance synthétique à qualifier"})
            os.rename(staged,dest)
    return "Deux styles personnels disponibles. Voix calme par défaut ; animateur sur sélection."

def revoke(confirm=False):
    if not confirm:
        raise ValueError("Confirmation requise.")
    for style in STYLES:
        dest=root()/style
        if dest.is_dir() and not dest.is_symlink():
            for name in ("profil.json","original.m4a","reference.wav"):
                (dest/name).unlink(missing_ok=True)
            if not any(dest.iterdir()):
                dest.rmdir()
