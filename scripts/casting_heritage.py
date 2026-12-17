"""Synthèse des références historiques et de la voix personnelle, sans téléchargement implicite."""
import os
import sys
import tempfile
import subprocess
import shutil
from pathlib import Path
import creation as c
import heritage_voix as h
import voix_privee as v

def choices():
    found=[]
    try:
        v.preferred()
        found.append(("Éboulé Miezan — calme et posé","personnelle"))
    except (ValueError,OSError):
        pass
    try:
        v.preferred("animation")
        found.append(("Éboulé Miezan — animateur de jeu","personnelle-animation"))
    except (ValueError,OSError):
        pass
    for key, item in h.PRIVATE.items():
        try:
            h.resolve(key)
            found.append((item["name"],key))
        except (ValueError,OSError,KeyError,TypeError):
            pass
    import voix_afrique as africa
    found.extend((x['name']+' — '+x['pays'],x['id']) for x in africa.available())
    return found

def speak(key,text,consent):
    if not consent:
        raise ValueError("Autorisation de synthèse requise.")
    if not isinstance(text,str) or not 1<=len(text.strip())<=500:
        raise ValueError("Texte de 1 à 500 caractères requis.")
    if key in ("personnelle","personnelle-animation"):
        ref=v.preferred("animation") if key=="personnelle-animation" else v.preferred(); speed=100
    elif key.startswith("AF-"):
        import voix_afrique as africa
        record,ref=africa.resolve(key);speed=100
    else:
        record,ref=h.resolve(key); speed=int(record["speed"])
    return synthesize_reference(ref,text,speed)

def synthesize_reference(ref,text,speed):
    if not isinstance(text,str) or not 1<=len(text.strip())<=500:raise ValueError("Texte invalide.")
    script=Path(__file__).resolve().parent/"cloner_voix.py"
    with tempfile.TemporaryDirectory(prefix="eboule-heritage-") as tmp:
        out=Path(tmp)/"synthese"
        env=dict(os.environ,DEEG_REFERENCE_PATH=str(ref.resolve()),
                 DEEG_TEXT=text.strip(),DEEG_SPEED=str(speed),DEEG_CLONE_OUT=str(out),
                 HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_DATASETS_OFFLINE="1")
        subprocess.run([sys.executable,str(script)],env=env,check=True,
                       capture_output=True,timeout=1800)
        source=out/"narrateur_deeg.wav"
        if not source.is_file():
            raise ValueError("Le moteur n'a pas produit de WAV.")
        target=c.destination("voix-heritage","wav")
        shutil.copyfile(source,target)
    return str(target)
