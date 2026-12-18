"""Retouches locales, sans téléchargement ni API implicites."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import numpy as np
from PIL import Image,ImageOps
import creation as c

MODELS=lambda:c.OUT.parent/".modeles"


def picture(path):
    with Image.open(path or "") as im:
        if im.format not in ("PNG","JPEG","WEBP") or max(im.size)>8192:
            raise ValueError("Image PNG, JPEG ou WebP, maximum 8192 pixels.")
        return ImageOps.exif_transpose(im).convert("RGB")


def remove_background(path):
    # U2-Net ONNX, inférence directe : pas de téléchargement rembg.
    import onnxruntime as ort
    model=MODELS()/"u2net"/"u2net.onnx"
    if not model.is_file():
        raise ValueError("Installez le modèle U2-Net ONNX local.")
    im=picture(path)
    session=ort.InferenceSession(str(model),providers=["CPUExecutionProvider"])
    arr=np.asarray(im.resize((320,320),Image.Resampling.LANCZOS),dtype=np.float32)
    arr/=max(float(arr.max()),1e-6)
    arr=(arr-np.array([.485,.456,.406],dtype=np.float32))/np.array([.229,.224,.225],dtype=np.float32)
    tensor=np.transpose(arr,(2,0,1))[None].astype(np.float32)
    mask=np.asarray(session.run(None,{session.get_inputs()[0].name:tensor})[0]).squeeze()
    if mask.shape!=(320,320) or not np.isfinite(mask).all():
        raise ValueError("Sortie U2-Net incompatible.")
    lo,hi=float(mask.min()),float(mask.max())
    if hi-lo<1e-6:
        raise ValueError("Masque uniforme : vérifiez l'image et le modèle.")
    alpha=Image.fromarray(((mask-lo)/(hi-lo)*255).astype(np.uint8)).resize(im.size,Image.Resampling.LANCZOS)
    im.putalpha(alpha)
    out=c.destination("detourage","png")
    im.save(out)
    return str(out)


def upscale(path,scale,mode):
    im=picture(path)
    scale=int(scale)
    if scale not in (2,4) or im.width*im.height*scale**2>64_000_000:
        raise ValueError("Résolution finale trop élevée.")
    target=c.destination("agrandissement","png")
    if mode=="Classique":
        im.resize((im.width*scale,im.height*scale),Image.Resampling.LANCZOS).save(target)
    elif mode=="Real-ESRGAN local":
        exe=os.environ.get("EBOULE_REALESRGAN_EXE","")
        models=MODELS()/"realesrgan"
        # realesrgan-x4plus works natively at x4; use the x2 output option only
        # if the installed binary supports it. This pilot restricts to x4.
        if scale!=4:
            raise ValueError("Le profil Real-ESRGAN proposé utilise le facteur 4.")
        if not Path(exe).is_file() or not all((models/f"realesrgan-x4plus.{ext}").is_file() for ext in ("param","bin")):
            raise ValueError("Installez l'exécutable NCNN Vulkan et le modèle x4plus.")
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/"input.png"
            dst=Path(tmp)/"output.png"
            im.save(src)
            subprocess.run([exe,"-i",str(src),"-o",str(dst),"-m",str(models),
                            "-n","realesrgan-x4plus","-s","4","-f","png"],
                           check=True,capture_output=True,timeout=600)
            with Image.open(dst) as result:
                if result.size!=(im.width*4,im.height*4):
                    raise ValueError("Dimensions Real-ESRGAN inattendues.")
                result.save(target)
    else:
        raise ValueError("Mode d'agrandissement inconnu.")
    return str(target)


def separate(path):
    path=Path(path or "")
    if not path.is_file() or path.suffix.lower() not in {".wav",".mp3",".flac",".m4a"}:
        raise ValueError("Choisissez un fichier audio local.")
    repo=MODELS()/"demucs"
    # Demucs --repo uses the supplied local repository instead of the remote repository.
    if not repo.is_dir() or not list(repo.glob("*.th")):
        raise ValueError("Installez le dépôt local des poids Demucs.")
    with tempfile.TemporaryDirectory() as tmp:
        import montage
        inp=Path(tmp)/"source.wav"
        montage.run(["ffmpeg","-nostdin","-v","error","-protocol_whitelist","file,pipe",
                     "-i",str(path.resolve()),"-map","0:a:0","-t","600","-ar","44100","-ac","2",str(inp)])
        out=Path(tmp)/"stems"
        # Use the official model API in an isolated subprocess, but deterministic
        # PCM I/O rather than torchaudio's optional save backends.
        script=Path(__file__).with_name("demucs_worker.py")
        subprocess.run([sys.executable,str(script),str(repo),str(inp),str(out)],
                       check=True,capture_output=True,timeout=1800)
        files=[]
        for name in ("vocals","no_vocals"):
            src=out/(name+".wav")
            if not src.is_file():
                raise ValueError("Piste Demucs absente.")
            target=c.destination("separation-"+name,"wav")
            shutil.copyfile(src,target)
            files.append(str(target))
        return files
