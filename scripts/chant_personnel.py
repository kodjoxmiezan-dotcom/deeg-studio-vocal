"""Conversion chantée locale : Demucs, Seed-VC, remixage.
Le moteur externe est installé par l'administrateur ; aucune commande issue du LLM.
"""
import os
import subprocess
import tempfile
from pathlib import Path
import wave
import math
import creation as c
import montage as m
import voix_privee as v
import projets_montage as pm
import retouches_locales as r


def config():
    values=[os.environ.get(k,"") for k in ("EBOULE_SEEDVC_DIR","EBOULE_SEEDVC_PYTHON",
                                          "EBOULE_SEEDVC_CHECKPOINT","EBOULE_SEEDVC_CONFIG")]
    if not all(values):
        raise ValueError("Configurez les chemins locaux Seed-VC, Python, checkpoint et YAML.")
    repo,python,checkpoint,yaml=map(lambda p:Path(p).resolve(),values)
    if not (repo/"inference.py").is_file() or not all(p.is_file() for p in (python,checkpoint,yaml)):
        raise ValueError("Installation Seed-VC incomplète.")
    return repo,python,checkpoint,yaml


def voice_digest():
    return pm.digest(v.preferred())


def convert(source,expected_digest,steps=25):
    ref=v.preferred()
    if pm.digest(ref)!=expected_digest:
        raise ValueError("La référence préférentielle a changé ; créez une nouvelle mission.")
    return convert_reference(source,ref,expected_digest,steps,True)


def convert_reference(source,ref,expected_digest,steps=25,consent=False):
    """Explicit local reference; used for synthetic qualification as well as production."""
    if consent is not True:raise ValueError("Autorisation locale requise.")
    source,ref=Path(source).resolve(strict=True),Path(ref).resolve(strict=True)
    if not source.is_file() or not ref.is_file() or pm.digest(ref)!=expected_digest:
        raise ValueError("Référence ou source invalide.")
    repo,python,checkpoint,yaml=config()
    if steps not in (15,25,35):
        raise ValueError("Profil Seed-VC non reconnu.")
    target=c.destination("chant-personnel","wav")
    with tempfile.TemporaryDirectory(prefix="eboule-seed-") as tmp:
        folder=Path(tmp)
        # Only local files and configured weights; offline settings for common model libraries.
        env=dict(os.environ,HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_DATASETS_OFFLINE="1")
        subprocess.run([str(python),str(repo/"inference.py"),"--source",str(Path(source).resolve()),
                        "--target",str(ref.resolve()),"--output",str(folder),
                        "--checkpoint",str(checkpoint),"--config",str(yaml),
                        "--diffusion-steps",str(steps),"--length-adjust","1.0",
                        "--f0-condition","True","--auto-f0-adjust","False",
                        "--semi-tone-shift","0"],cwd=repo,env=env,check=True,capture_output=True,timeout=3600)
        files=list(folder.glob("*.wav"))
        if len(files)!=1 or files[0].is_symlink():
            raise ValueError("Seed-VC n'a pas produit un unique WAV.")
        # Decode/normalize output into a standard PCM track.
        m.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe",
               "-i",str(files[0]),"-ar","44100","-ac","1","-c:a","pcm_s16le",str(target)])
    return str(target)


def duration(path):
    with wave.open(str(path),"rb") as w:
        return w.getnframes()/w.getframerate()


def remix(vocals,instrumental,expected):
    if not math.isfinite(expected) or not 0<expected<=300:
        raise ValueError("Durée de chant invalide.")
    if abs(duration(vocals)-expected)>max(.35,expected*.02):
        raise ValueError("Conversion vocale trop courte ou désalignée ; remix refusé.")
    target=c.destination("chanson-voix-personnelle","wav")
    try:
        m.run(["ffmpeg","-nostdin","-v","error","-i",str(vocals),"-i",str(instrumental),
               "-filter_complex",
               "[0:a]aresample=44100,aformat=channel_layouts=stereo,apad[v];"
               "[1:a]aresample=44100,aformat=channel_layouts=stereo,apad[i];"
               "[v][i]amix=inputs=2:normalize=1,alimiter=limit=0.95[a]",
               "-map","[a]","-t",str(expected),"-c:a","pcm_s16le",str(target)])
        if abs(duration(target)-expected)>.1:
            raise ValueError("Durée du remix non conforme.")
        return str(target)
    except Exception:
        target.unlink(missing_ok=True)
        raise


def preflight():
    config()
    voice_digest()
    repo=r.MODELS()/"demucs"
    if not repo.is_dir() or not list(repo.glob("*.th")):
        raise ValueError("Installez les poids Demucs locaux.")
    return True
